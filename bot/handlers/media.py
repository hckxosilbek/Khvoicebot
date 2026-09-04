from __future__ import annotations
"""Media processing & Social Media Downloader handler — the core of the bot.

Handles voice, audio, video, video_note, documents, and URL Links.
Downloads from Instagram, YouTube, TikTok, Facebook -> Transcribes & Translates!
"""

import uuid
import os
import re
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup

from bot.config import config
from bot.keyboards.inline import get_format_keyboard, get_premium_keyboard
from bot.services.transcription import transcription_service
from bot.services.audio_converter import AudioConverter
from bot.services.downloader import VideoDownloader  # Yangi yuklovchi xizmatimiz
from bot.database.queries import check_daily_limit, update_usage, save_transcription
from bot.utils.text_formatter import escape_html, format_duration, format_file_size
from bot.utils.progress import (
    update_progress,
    build_progress_message,
    ProcessingStage,
)

router = Router()

# Vaqtinchalik keshlar (foydalanuvchi ma'lumotlari uchun)
transcription_cache: dict[str, dict] = {}
url_cache: dict[str, str] = {}

MAX_FILE_SIZE = config.max_file_size_mb * 1024 * 1024  # bytes

# 🚀 1. REGEX - Ijtimoiy tarmoqlar linklarini aniqlash uchun
URL_PATTERN = re.compile(
    r'(https?://(?:www\.)?(?:instagram\.com|youtube\.com|youtu\.be|tiktok\.com|facebook\.com)/?\S*)', 
    re.IGNORECASE
)


def get_languages_keyboard(cache_key: str) -> InlineKeyboardMarkup:
    """Tarjima qilish uchun 8 ta til tugmasini qaytaradi."""
    builder = InlineKeyboardBuilder()
    languages = {
        "Uzbek 🇺🇿": f"tl_{cache_key}_uz", "English 🇬🇧": f"tl_{cache_key}_en",
        "Russian 🇷🇺": f"tl_{cache_key}_ru", "Turkish 🇹🇷": f"tl_{cache_key}_tr",
        "Korean 🇰🇷": f"tl_{cache_key}_ko", "German 🇩🇪": f"tl_{cache_key}_de",
        "French 🇫🇷": f"tl_{cache_key}_fr", "Spanish 🇪🇸": f"tl_{cache_key}_es"
    }
    for text, callback_data in languages.items():
        builder.button(text=text, callback_data=callback_data)
    builder.adjust(2)
    return builder.as_markup()


def get_tts_languages_keyboard(text_id: str) -> InlineKeyboardMarkup:
    """Matnni ovozlashtirish uchun til tugmalarini qaytaradi."""
    builder = InlineKeyboardBuilder()
    languages = {
        "O'zbekcha 🇺🇿": f"tts_{text_id}_uz",  # gTTS da 'uz' yo'qligi sababli muqobil (yoki 'en'/'ru')
        "English 🇬🇧": f"tts_{text_id}_en",
        "Russian 🇷🇺": f"tts_{text_id}_ru", 
        "Turkish 🇹🇷": f"tts_{text_id}_tr",
        "Korean 🇰🇷": f"tts_{text_id}_ko", 
        "German 🇩🇪": f"tts_{text_id}_de",
        "French 🇫🇷": f"tts_{text_id}_fr", 
        "Spanish 🇪🇸": f"tts_{text_id}_es"
    }
    for text, callback_data in languages.items():
        builder.button(text=text, callback_data=callback_data)
    builder.adjust(2)
    return builder.as_markup()


def get_download_format_keyboard(url_id: str) -> InlineKeyboardMarkup:
    """Link tashlanganda Video yoki Audio tanlash tugmalari."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🎥 Video (.MP4)", callback_data=f"dl_{url_id}_video")
    builder.button(text="🎵 Audio (.MP3)", callback_data=f"dl_{url_id}_audio")
    builder.adjust(2)
    return builder.as_markup()


def get_post_download_keyboard(cache_key: str) -> InlineKeyboardMarkup:
    """Video yuklangandan keyin uni matnga o'girish tugmasi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Ushbu videoni matnga (Transkripsiya) o'girish", callback_data=f"convert_{cache_key}")
    return builder.as_markup()


def _get_media_info(message: Message) -> tuple | None:
    """Extract media object, file type label, and file extension."""
    if message.voice: return message.voice, "voice", ".ogg"
    elif message.audio: return message.audio, "audio", ".mp3"
    elif message.video: return message.video, "video", ".mp4"
    elif message.video_note: return message.video_note, "video_note", ".mp4"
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


# ── 2. FOYDALANUVCHI LINK TASHASHLAGANDA ──
@router.message(F.text & F.text.regexp(URL_PATTERN))
async def handle_url_message(message: Message):
    match = URL_PATTERN.search(message.text)
    url = match.group(1)
    
    url_id = uuid.uuid4().hex[:10]
    url_cache[url_id] = url  # Linkni vaqtincha saqlaymiz
    
    await message.answer(
        "📥 <b>Ijtimoiy tarmoq linki aniqlandi!</b>\n\n"
        "Ushbu mediani qaysi formatda yuklashni xohlaysiz?",
        reply_markup=get_download_format_keyboard(url_id)
    )


# ── 3. VIDEO/AUDIO YUKLASH CALLBACK HANDLER ──
@router.callback_query(F.data.startswith("dl_"))
async def handle_download_callback(callback: CallbackQuery, bot: Bot):
    data_parts = callback.data.split("_")
    url_id = data_parts[1]
    dl_type = data_parts[2]
    
    url = url_cache.get(url_id)
    if not url:
        await callback.answer("❌ Havola muddati tugagan. Iltimos qayta yuboring.", show_alert=True)
        return
        
    await callback.answer("⚡ Yuklash boshlandi...")
    status_msg = await callback.message.edit_text("⏳ Tizim ijtimoiy tarmoqdan mediani yuklab olmoqda, iltimos kuting...")
    
    # Faylni yuklab olish
    file_path = await VideoDownloader.download_media(url, dl_type)
    
    if not file_path or not os.path.exists(file_path):
        await status_msg.edit_text("❌ Afsuski, ushbu linkdan mediani yuklab bo'lmadi. Havola cheklangan yoki yopiq bo'lishi mumkin.")
        return
        
    try:
        from aiogram.types import FSInputFile
        
        # Unikal kesh kaliti (Keyinchalik transkripsiya qilish uchun)
        cache_key = f"{callback.from_user.id}_{uuid.uuid4().hex[:8]}"
        
        if dl_type == "audio":
            # Agar audio bo'lsa srazu yuborish
            audio_file = FSInputFile(file_path)
            await status_msg.delete()
            sent_msg = await bot.send_audio(chat_id=callback.message.chat.id, audio=audio_file, caption="🎵 Audio muvaffaqiyatli yuklandi!")
            
            # Kelajakda transkripsiya qila olishi uchun keshga path'ni yozib qo'yamiz
            transcription_cache[cache_key] = {"file_path": file_path, "file_type": "audio"}
            await bot.send_message(callback.message.chat.id, "💡 Ushbu yuklangan audiodagi gaplarni matnga o'giriysizmi?", reply_markup=get_post_download_keyboard(cache_key))
        else:
            # Agar video bo'lsa
            video_file = FSInputFile(file_path)
            await status_msg.delete()
            sent_msg = await bot.send_video(chat_id=callback.message.chat.id, video=video_file, caption="🎥 Video muvaffaqiyatli yuklandi!")
            
            transcription_cache[cache_key] = {"file_path": file_path, "file_type": "video"}
            await bot.send_message(callback.message.chat.id, "💡 Ushbu yuklangan videodagi gaplarni matnga o'giriysizmi?", reply_markup=get_post_download_keyboard(cache_key))
            
    except Exception as e:
        await callback.message.answer(f"❌ Faylni yuborishda xatolik: {str(e)}")
        if os.path.exists(file_path): os.remove(file_path)


# ── 4. YUKLANGAN VIDEONI MATNGA O'GIRISH BUTTON CALLBACK ──
@router.callback_query(F.data.startswith("convert_"))
async def handle_downloaded_media_transcription(callback: CallbackQuery, bot: Bot, db_pool):
    cache_key = callback.data.replace("convert_", "")
    media_data = transcription_cache.get(cache_key)
    
    if not media_data:
        await callback.answer("❌ Fayl keshdan o'chib ketgan. Iltimos qayta link yuboring.", show_alert=True)
        return
        
    file_path = media_data["file_path"]
    file_type = media_data["file_type"]
    
    await callback.answer("📝 Transkripsiya boshlandi...")
    progress_msg = await callback.message.edit_text("🔄 Ovoz to'lqinlari tahlil qilinmoqda...")
    
    try:
        # Convert to MP3 agar video bo'lsa
        await update_progress(progress_msg, ProcessingStage.CONVERTING)
        mp3_path = await AudioConverter.convert_to_mp3(file_path)
        duration = await AudioConverter.get_duration(mp3_path)
        
        # Transcribe
        await update_progress(progress_msg, ProcessingStage.TRANSCRIBING)
        chunks = await AudioConverter.split_audio(mp3_path)
        
        if len(chunks) > 1:
            raw_text = await transcription_service.transcribe_chunks(chunks)
        else:
            raw_text = await transcription_service.transcribe(mp3_path)
            
        if not raw_text:
            await progress_msg.edit_text("😔 Videoda hech qanday nutq aniqlanmadi.")
            return
            
        # Keshni yangilash
        new_cache_key = f"{callback.from_user.id}_{callback.message.message_id}"
        transcription_cache[new_cache_key] = {
            "raw_text": raw_text,
            "processed_text": raw_text,
            "duration": duration,
            "file_type": file_type,
            "user_name": callback.from_user.full_name,
        }
        
        text_preview = raw_text[:200] + "..." if len(raw_text) > 200 else raw_text
        
        await progress_msg.edit_text(
            f"✅ <b>Video transkripsiyasi tayyor!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"⏱ Davomiyligi: {format_duration(duration)}\n"
            f"📝 Asl matn belgilari: {len(raw_text)}\n\n"
            f"💬 <b>Asl matndan namuna:</b>\n"
            f"<i>{escape_html(text_preview)}</i>\n\n"
            f"🌐 Matnni qaysi tilga (masalan Nemis tiliga) o'zgartirishni xohlaysiz?",
            reply_markup=get_languages_keyboard(new_cache_key),
        )
        
        # Vaqtinchalik mp3larni tozalash
        if mp3_path != file_path and os.path.exists(mp3_path): os.remove(mp3_path)
        if os.path.exists(file_path): os.remove(file_path)
        
    except Exception as e:
        await progress_msg.edit_text(f"❌ Transkripsiyada xatolik: {str(e)}")


# ── 5. ODDIY AUDIO VA OGG XABARLARNI QABUL QILISH ──
@router.message(F.voice | F.audio | F.video | F.video_note)
async def handle_media(message: Message, bot: Bot, db_pool):
    await _process_media(message, bot, db_pool)


@router.message(F.document)
async def handle_document(message: Message, bot: Bot, db_pool):
    if message.document.mime_type and (
        message.document.mime_type.startswith("audio/") or message.document.mime_type.startswith("video/")
    ):
        await _process_media(message, bot, db_pool)


async def _process_media(message: Message, bot: Bot, db_pool):
    media_info = _get_media_info(message)
    if not media_info: return

    media, file_type, ext = media_info
    temp_files: list[str] = []
    progress_msg = None

    try:
        file_size = getattr(media, "file_size", 0) or 0
        if file_size > MAX_FILE_SIZE:
            await message.answer(f"⚠️ <b>Fayl hajmi juda katta!</b>\n\nLimit: {config.max_file_size_mb} MB")
            return

        has_remaining, remaining = await check_daily_limit(db_pool, message.from_user.id)
        if not has_remaining:
            await message.answer("⏰ <b>Kunlik limit tugadi!</b>", reply_markup=get_premium_keyboard())
            return

        progress_msg = await message.answer(build_progress_message(ProcessingStage.DOWNLOADING))
        file = await bot.get_file(media.file_id)
        input_path = str(config.temp_dir / f"{uuid.uuid4().hex}{ext}")
        await bot.download_file(file.file_path, destination=input_path)
        temp_files.append(input_path)

        await update_progress(progress_msg, ProcessingStage.CONVERTING)
        mp3_path = await AudioConverter.convert_to_mp3(input_path)
        temp_files.append(mp3_path)

        duration = await AudioConverter.get_duration(mp3_path)
        if duration > remaining and remaining < 36000:
            await progress_msg.edit_text("⏰ <b>Limit yetarli emas!</b>", reply_markup=get_premium_keyboard())
            return

        await update_progress(progress_msg, ProcessingStage.TRANSCRIBING)
        chunks = await AudioConverter.split_audio(mp3_path)
        if len(chunks) > 1:
            for c in chunks:
                if c != mp3_path: temp_files.append(c)

        if len(chunks) > 1:
            raw_text = await transcription_service.transcribe_chunks(chunks)
        else:
            raw_text = await transcription_service.transcribe(mp3_path)

        if not raw_text:
            await progress_msg.edit_text("😔 <b>Nutq aniqlanmadi</b>")
            return

        cache_key = f"{message.from_user.id}_{message.message_id}"
        transcription_cache[cache_key] = {
            "raw_text": raw_text, "processed_text": raw_text,
            "duration": duration, "file_type": file_type, "user_name": message.from_user.full_name,
        }

        await update_usage(db_pool, message.from_user.id, duration)
        await save_transcription(db_pool, message.from_user.id, file_type, duration, len(raw_text))

        text_preview = raw_text[:200] + "..." if len(raw_text) > 200 else raw_text
        await progress_msg.edit_text(
            f"✅ <b>Transkripsiya muvaffaqiyatli!</b>\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"⏱ Davomiyligi: {format_duration(duration)}\n💬 <b>Asl matn:</b>\n<i>{escape_html(text_preview)}</i>\n\n"
            f"🌐 Matnni qaysi tilga o'zgartirishni (tarjima qilishni) xohlaysiz?",
            reply_markup=get_languages_keyboard(cache_key),
        )
    except Exception as e:
        if progress_msg: await progress_msg.edit_text(f"❌ Xatolik: {str(e)}")
    finally:
        for f in temp_files: AudioConverter.cleanup(f)


# ── 6. MATNNI TRANSLATE QILISH CALLBACK ──
@router.callback_query(F.data.startswith("tl_"))
async def handle_translation_callback(callback: CallbackQuery):
    data_parts = callback.data.split("_")
    if len(data_parts) < 4: return
    user_id, message_id, lang_code = data_parts[1], data_parts[2], data_parts[3]
    
    cache_key = f"{user_id}_{message_id}"
    cache_data = transcription_cache.get(cache_key)
    
    if not cache_data:
        await callback.answer("❌ Ma'lumot topilmadi.", show_alert=True)
        return

    lang_map = {"uz": "O'zbek tili", "en": "Ingliz tili", "ru": "Rus tili", "tr": "Turk tili", "ko": "Koreys tili", "de": "Nemis tili", "fr": "Fransuz tili", "es": "Ispan tili"}
    target_lang = lang_map.get(lang_code, "Ingliz tili")

    await callback.answer(f"⏳ Matn {target_lang}ga tarjima qilinmoqda...")
    await callback.message.edit_text("⏳ Groq AI matnni tarjima qilmoqda, iltimos kuting...")

    raw_text = cache_data["raw_text"]
    translated_text = await transcription_service.post_process(raw_text, target_lang)
    transcription_cache[cache_key]["processed_text"] = translated_text

    await callback.message.edit_text(
        f"🌐 <b>Tarjima tayyor ({target_lang})!</b>\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{escape_html(translated_text[:3500])}\n\n👇 Endi matnni qanday formatda yuklab olishni xohlaysiz?",
        reply_markup=get_format_keyboard(cache_key)
    )


# ── 7. TEXT-TO-SPEECH (MATNNI AUDIO QILISH CHINGIZ) ──
@router.message(F.text & ~F.text.startswith('/'))
async def handle_text_for_speech(message: Message):
    text_id = uuid.uuid4().hex[:10]
    cache_key = f"text_{message.from_user.id}_{text_id}"
    transcription_cache[cache_key] = {"raw_text": message.text, "user_id": message.from_user.id}
    await message.answer("📝 Matn qabul qilindi!\n\n👇 Uni qaysi tilda ovozlashtirishni xohlaysiz?", reply_markup=get_tts_languages_keyboard(text_id))


import edge_tts
from aiogram.types import FSInputFile

# Microsoft Edge Neural (Tabiiy) ovozlar lug'ati
VOICE_MAP = {
    "uz": "uz-UZ-MadinaNeural",    # O'zbekcha tabiiy ayol ovozi
    "en": "en-US-AriaNeural",      # Inglizcha
    "ru": "ru-RU-SvetlanaNeural",  # Ruscha
    "tr": "tr-TR-AhmetNeural",     # Turkcha
    "ko": "ko-KR-SunHiNeural",     # Koreyscha
    "de": "de-DE-KatjaNeural",     # Nemischa
    "fr": "fr-FR-DeniseNeural",    # Fransuzcha
    "es": "es-ES-ElviraNeural"     # Ispancha
}

@router.callback_query(F.data.startswith("tts_"))
async def handle_tts_callback(callback: CallbackQuery, bot: Bot):
    data_parts = callback.data.split("_")
    text_id, lang_code = data_parts[1], data_parts[2]
    user_id = callback.from_user.id
    
    cache_key = f"text_{user_id}_{text_id}"
    cache_data = transcription_cache.get(cache_key)
    
    if not cache_data:
        await callback.answer("❌ Matn topilmadi yoki muddati tugagan.", show_alert=True)
        return

    text_to_speak = cache_data.get("raw_text")
    await callback.answer("🎙 Tabiiy ovozda tayyorlanmoqda...")
    status_msg = await callback.message.edit_text("⏳ Matn sun'iy intellekt orqali tabiiy (Neural) ovozga o'girilmoqda...")

    try:
        audio_filename = f"tts_{uuid.uuid4().hex[:8]}.mp3"
        audio_path = str(config.temp_dir / audio_filename)

        # Tanlangan til uchun tabiy ovoz tanlash
        voice = VOICE_MAP.get(lang_code, "uz-UZ-MadinaNeural")

        # Edge TTS orqali audio yaratish
        communicate = edge_tts.Communicate(text_to_speak, voice)
        await communicate.save(audio_path)

        # Audioni foydalanuvchiga yuborish
        audio_file = FSInputFile(audio_path)
        await status_msg.delete()
        await bot.send_audio(
            chat_id=callback.message.chat.id,
            audio=audio_file,
            caption="🔊 Matn tabiiy ovozda muvaffaqiyatli o'qib berildi!"
        )

        # Vaqtinchalik audio faylni o'chirish
        if os.path.exists(audio_path):
            os.remove(audio_path)

    except Exception as e:
        await callback.message.edit_text(f"❌ Ovozlashtirishda xatolik yuz berdi: {str(e)}")