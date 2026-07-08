"""Callback query handlers for inline keyboard buttons."""

from aiogram import Router, F
from aiogram.types import CallbackQuery, BufferedInputFile

from bot.handlers.media import transcription_cache
from bot.services.pdf_generator import generate_pdf
from bot.utils.text_formatter import escape_html, split_long_text, format_duration

router = Router()


@router.callback_query(F.data.startswith("format:text:"))
async def handle_text_format(callback: CallbackQuery):
    """Send transcription as text in chat."""
    await callback.answer()

    cache_key = callback.data.split(":", 2)[2]
    data = transcription_cache.get(cache_key)

    if not data:
        await callback.message.edit_text(
            "⚠️ <b>Ma'lumot topilmadi</b>\n\n"
            "Transkripsiya vaqti o'tgan. Iltimos, faylni qayta yuboring."
        )
        return

    text = data["processed_text"]
    duration = data.get("duration", 0)

    # Split if text is too long for one message
    chunks = split_long_text(text, max_length=3800)

    # Edit original message to show completion
    await callback.message.edit_text(
        f"📝 <b>Transkripsiya matni</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⏱ {format_duration(duration)} | "
        f"📊 {len(text)} belgi"
    )

    # Send text in code blocks for easy copying
    for i, chunk in enumerate(chunks):
        if len(chunks) > 1:
            header = f"📄 <b>Qism {i + 1}/{len(chunks)}</b>\n\n"
        else:
            header = ""

        await callback.message.answer(
            f"{header}<code>{escape_html(chunk)}</code>"
        )

    # Clean up cache
    transcription_cache.pop(cache_key, None)


@router.callback_query(F.data.startswith("format:pdf:"))
async def handle_pdf_format(callback: CallbackQuery):
    """Generate and send PDF document."""
    await callback.answer("📄 PDF tayyorlanmoqda...")

    cache_key = callback.data.split(":", 2)[2]
    data = transcription_cache.get(cache_key)

    if not data:
        await callback.message.edit_text(
            "⚠️ <b>Ma'lumot topilmadi</b>\n\n"
            "Transkripsiya vaqti o'tgan. Iltimos, faylni qayta yuboring."
        )
        return

    text = data["processed_text"]
    duration = data.get("duration", 0)
    user_name = data.get("user_name", "")

    try:
        # Generate PDF
        pdf_bytes = generate_pdf(
            text=text,
            title="Transkripsiya",
            author=user_name,
            duration_str=format_duration(duration),
        )

        # Send PDF
        pdf_file = BufferedInputFile(
            file=pdf_bytes,
            filename=f"Transkripsiya_{cache_key[:8]}.pdf",
        )

        await callback.message.edit_text(
            "📄 <b>PDF hujjat tayyor!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━"
        )

        await callback.message.answer_document(
            document=pdf_file,
            caption=(
                f"📄 <b>Transkripsiya hujjati</b>\n"
                f"⏱ Davomiyligi: {format_duration(duration)}\n"
                f"📊 Belgilar: {len(text)}"
            ),
        )

    except Exception as e:
        await callback.message.edit_text(
            f"❌ <b>PDF yaratishda xatolik</b>\n\n"
            f"<code>{escape_html(str(e)[:200])}</code>"
        )

    finally:
        # Clean up cache
        transcription_cache.pop(cache_key, None)


@router.callback_query(F.data == "premium:info")
async def handle_premium_info(callback: CallbackQuery):
    """Show premium subscription information."""
    await callback.answer()

    await callback.message.edit_text(
        "💎 <b>Premium obuna</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>Premium afzalliklari:</b>\n\n"
        "✅ Kunlik limit — <b>Cheksiz</b>\n"
        "✅ Ustuvor navbat — <b>Tezkor</b>\n"
        "✅ Katta fayllar — <b>50 MB gacha</b>\n"
        "✅ Professional PDF — <b>Maxsus dizayn</b>\n\n"
        "💰 <b>Narx:</b> Admin bilan bog'laning\n\n"
        "📩 Premium faollashtirish uchun \n"
        "admin bilan bog'laning."
    )


@router.callback_query(F.data == "action:cancel")
async def handle_cancel(callback: CallbackQuery):
    """Cancel current operation."""
    await callback.answer("Bekor qilindi")
    await callback.message.delete()
