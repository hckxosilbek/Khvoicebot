from __future__ import annotations
"""Media processing handlers — the core of the bot.

Handles voice, audio, video, video_note, and document messages.
Runs the full pipeline: download → convert → transcribe → post-process → present.
"""

import uuid
from aiogram import Router, F, Bot
from aiogram.types import Message

from bot.config import config
from bot.keyboards.inline import get_format_keyboard, get_premium_keyboard
from bot.services.transcription import transcription_service
from bot.services.audio_converter import AudioConverter
from bot.database.queries import check_daily_limit, update_usage, save_transcription
from bot.utils.text_formatter import escape_html, format_duration, format_file_size
from bot.utils.progress import (
    update_progress,
    build_progress_message,
    ProcessingStage,
)

router = Router()

# Temporary cache for transcription results (keyed by user_id_message_id)
transcription_cache: dict[str, dict] = {}

MAX_FILE_SIZE = config.max_file_size_mb * 1024 * 1024  # bytes


def _get_media_info(message: Message) -> tuple | None:
    """Extract media object, file type label, and file extension from a message."""
    if message.voice:
        return message.voice, "voice", ".ogg"
    elif message.audio:
        return message.audio, "audio", ".mp3"
    elif message.video:
        return message.video, "video", ".mp4"
    elif message.video_note:
        return message.video_note, "video_note", ".mp4"
    elif message.document:
        doc = message.document
        if doc.mime_type:
            if doc.mime_type.startswith("audio/"):
                ext = "." + (doc.file_name or "audio.mp3").rsplit(".", 1)[-1]
                return doc, "audio_doc", ext
            elif doc.mime_type.startswith("video/"):
                ext = "." + (doc.file_name or "video.mp4").rsplit(".", 1)[-1]
                return doc, "video_doc", ext
    return None


@router.message(F.voice | F.audio | F.video | F.video_note)
async def handle_media(message: Message, bot: Bot, db_pool):
    """Process voice, audio, video, and video_note messages."""
    await _process_media(message, bot, db_pool)


@router.message(F.document)
async def handle_document(message: Message, bot: Bot, db_pool):
    """Process documents that are audio or video files."""
    if message.document.mime_type and (
        message.document.mime_type.startswith("audio/")
        or message.document.mime_type.startswith("video/")
    ):
        await _process_media(message, bot, db_pool)


async def _process_media(message: Message, bot: Bot, db_pool):
    """Core media processing pipeline."""
    media_info = _get_media_info(message)
    if not media_info:
        return

    media, file_type, ext = media_info
    temp_files: list[str] = []
    progress_msg = None

    try:
        # ── 1. Check file size ──
        file_size = getattr(media, "file_size", 0) or 0
        if file_size > MAX_FILE_SIZE:
            await message.answer(
                f"⚠️ <b>Fayl hajmi juda katta!</b>\n\n"
                f"📦 Fayl: {format_file_size(file_size)}\n"
                f"📏 Limit: {config.max_file_size_mb} MB\n\n"
                f"<i>Iltimos, kichikroq fayl yuboring.</i>"
            )
            return

        # ── 2. Check daily limit ──
        has_remaining, remaining = await check_daily_limit(
            db_pool, message.from_user.id
        )
        if not has_remaining:
            await message.answer(
                "⏰ <b>Kunlik limit tugadi!</b>\n\n"
                "Sizning bugungi bepul limitingiz tugagan.\n"
                "Ertaga qayta urinib ko'ring yoki \n"
                "Premium obunaga o'ting! 💎",
                reply_markup=get_premium_keyboard(),
            )
            return

        # ── 3. Send progress — DOWNLOADING ──
        progress_msg = await message.answer(
            build_progress_message(ProcessingStage.DOWNLOADING)
        )

        # ── 4. Download file from Telegram ──
        file = await bot.get_file(media.file_id)
        input_path = str(config.temp_dir / f"{uuid.uuid4().hex}{ext}")
        await bot.download_file(file.file_path, destination=input_path)
        temp_files.append(input_path)

        # ── 5. Convert to MP3 ──
        await update_progress(progress_msg, ProcessingStage.CONVERTING)
        mp3_path = await AudioConverter.convert_to_mp3(input_path)
        temp_files.append(mp3_path)

        # ── 6. Get duration ──
        duration = await AudioConverter.get_duration(mp3_path)

        # Check if audio duration exceeds remaining limit
        if duration > remaining and remaining < 36000:
            await progress_msg.edit_text(
                f"⏰ <b>Limit yetarli emas!</b>\n\n"
                f"Audio davomiyligi: {format_duration(duration)}\n"
                f"Qolgan limit: {format_duration(remaining)}\n\n"
                f"💎 Premium obuna bilan cheksiz foydalaning!",
                reply_markup=get_premium_keyboard(),
            )
            return

        # ── 7. Transcribe ──
        await update_progress(progress_msg, ProcessingStage.TRANSCRIBING)

        # Split large files into chunks
        chunks = await AudioConverter.split_audio(mp3_path)
        if len(chunks) > 1:
            for c in chunks:
                if c != mp3_path:
                    temp_files.append(c)

        if len(chunks) > 1:
            raw_text = await transcription_service.transcribe_chunks(chunks)
        else:
            raw_text = await transcription_service.transcribe(mp3_path)

        if not raw_text:
            await progress_msg.edit_text(
                "😔 <b>Nutq aniqlanmadi</b>\n\n"
                "Audio faylda nutq topilmadi. \n"
                "Iltimos, aniqroq audio yuboring."
            )
            return

        # ── 8. Post-process ──
        await update_progress(progress_msg, ProcessingStage.POST_PROCESSING)
        processed_text = await transcription_service.post_process(raw_text)

        # ── 9. Cache result ──
        cache_key = f"{message.from_user.id}_{message.message_id}"
        transcription_cache[cache_key] = {
            "raw_text": raw_text,
            "processed_text": processed_text,
            "duration": duration,
            "file_type": file_type,
            "user_name": message.from_user.full_name,
        }

        # ── 10. Update database ──
        await update_usage(db_pool, message.from_user.id, duration)
        await save_transcription(
            db_pool,
            message.from_user.id,
            file_type,
            duration,
            len(processed_text),
        )

        # ── 11. Show format selection ──
        text_preview = (
            processed_text[:200] + "..."
            if len(processed_text) > 200
            else processed_text
        )

        await progress_msg.edit_text(
            f"✅ <b>Transkripsiya tayyor!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"⏱ Davomiyligi: {format_duration(duration)}\n"
            f"📝 Belgilar soni: {len(processed_text)}\n\n"
            f"💬 <b>Ko'rib chiqish:</b>\n"
            f"<i>{escape_html(text_preview)}</i>\n\n"
            f"👇 Qaysi formatda olishni tanlang:",
            reply_markup=get_format_keyboard(cache_key),
        )

    except Exception as e:
        error_text = (
            "❌ <b>Xatolik yuz berdi</b>\n\n"
            "Faylni qayta ishlashda muammo chiqdi.\n"
            "Iltimos, qayta urinib ko'ring.\n\n"
            f"<code>{escape_html(str(e)[:200])}</code>"
        )
        if progress_msg:
            try:
                await progress_msg.edit_text(error_text)
            except Exception:
                await message.answer(error_text)
        else:
            await message.answer(error_text)

    finally:
        # Always clean up temporary files
        for f in temp_files:
            AudioConverter.cleanup(f)
