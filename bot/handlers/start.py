"""/start, /help, and /mystats command handlers."""

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from bot.database.queries import get_user_stats
from bot.utils.text_formatter import format_duration

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, db_pool):
    """Welcome message with bot capabilities."""
    text = (
        "🎙 <b>Voice-to-Text AI System</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"Assalomu alaykum, <b>{message.from_user.full_name}</b>! 👋\n\n"
        "Men sizning audio va video fayllaringizni \n"
        "<b>sun'iy intellekt</b> yordamida matnga \n"
        "aylantirib beraman.\n\n"
        "📌 <b>Qo'llab-quvvatlanadigan formatlar:</b>\n"
        "├ 🎤 Ovozli xabarlar\n"
        "├ 🎵 Audio fayllar (.mp3, .wav, .ogg, .m4a)\n"
        "├ 🎬 Video fayllar (.mp4, .mov)\n"
        "└ ⭕ Dumaloq video xabarlar\n\n"
        "🌐 <b>Tillar:</b> O'zbek, Русский, English\n\n"
        "💡 <i>Shunchaki audio yoki video yuboring — \n"
        "qolganini men hal qilaman!</i>"
    )

    await message.answer(text)


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Help and usage guide."""
    text = (
        "📖 <b>Foydalanish qo'llanmasi</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>1.</b> Menga audio yoki video yuboring\n"
        "<b>2.</b> AI uni matnga aylantiradi\n"
        "<b>3.</b> Format tanlang:\n"
        "   📝 <b>Matn</b> — chatga yozib beradi\n"
        "   📄 <b>PDF</b> — professional hujjat\n\n"
        "⚙️ <b>Buyruqlar:</b>\n"
        "├ /start — Boshlash\n"
        "├ /help — Qo'llanma\n"
        "└ /mystats — Statistika\n\n"
        "⚠️ <b>Cheklovlar:</b>\n"
        "├ Fayl hajmi: maksimum 20 MB\n"
        "└ Kunlik limit: 5 daqiqa (bepul)\n\n"
        "💎 <b>Premium</b> — cheksiz foydalanish!"
    )

    await message.answer(text)


@router.message(Command("mystats"))
async def cmd_mystats(message: Message, db_pool):
    """Show user statistics."""
    stats = await get_user_stats(db_pool, message.from_user.id)

    if not stats:
        await message.answer(
            "📊 Sizda hali statistika yo'q. Biror audio yuboring!"
        )
        return

    premium_badge = "💎 Premium" if stats.get("is_premium") else "🆓 Bepul"
    used = format_duration(stats.get("daily_usage_seconds", 0))
    remaining = format_duration(stats.get("remaining_seconds", 0))
    total = stats.get("total_transcriptions", 0)

    text = (
        "📊 <b>Sizning statistikangiz</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 Status: <b>{premium_badge}</b>\n\n"
        f"📅 <b>Bugun:</b>\n"
        f"├ Ishlatilgan: {used}\n"
        f"└ Qolgan: {remaining}\n\n"
        f"📈 <b>Umumiy:</b>\n"
        f"└ Jami transkripsiyalar: <b>{total}</b>"
    )

    await message.answer(text)
