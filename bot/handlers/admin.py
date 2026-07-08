"""Admin-only command handlers."""

from aiogram import Router, Bot
from aiogram.filters import Command
from aiogram.types import Message

from bot.config import config
from bot.database.queries import get_global_stats, set_premium, get_all_user_ids

router = Router()


def is_admin(user_id: int) -> bool:
    """Check if a user is an admin."""
    return user_id in config.admin_ids


@router.message(Command("stats"))
async def cmd_stats(message: Message, db_pool):
    """Show global bot statistics (admin only)."""
    if not is_admin(message.from_user.id):
        return

    stats = await get_global_stats(db_pool)
    total_minutes = stats.get("total_audio_seconds", 0) / 60

    text = (
        "📊 <b>Admin Panel — Statistika</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 Foydalanuvchilar: <b>{stats.get('total_users', 0)}</b>\n"
        f"📝 Jami transkripsiyalar: <b>{stats.get('total_transcriptions', 0)}</b>\n"
        f"📅 Bugungi: <b>{stats.get('today_transcriptions', 0)}</b>\n"
        f"⏱ Jami audio: <b>{total_minutes:.1f} daqiqa</b>\n"
    )

    await message.answer(text)


@router.message(Command("premium"))
async def cmd_set_premium(message: Message, db_pool):
    """Grant premium to a user: /premium <user_id> [days]"""
    if not is_admin(message.from_user.id):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.answer(
            "📌 <b>Foydalanish:</b>\n"
            "<code>/premium 123456789</code> — 30 kunlik\n"
            "<code>/premium 123456789 90</code> — 90 kunlik"
        )
        return

    try:
        target_user_id = int(args[1])
        days = int(args[2]) if len(args) > 2 else 30
    except ValueError:
        await message.answer(
            "❌ Noto'g'ri format. User ID raqam bo'lishi kerak."
        )
        return

    success = await set_premium(db_pool, target_user_id, days)

    if success:
        await message.answer(
            f"✅ <b>Premium faollashtirildi!</b>\n\n"
            f"👤 User ID: <code>{target_user_id}</code>\n"
            f"📅 Muddat: {days} kun"
        )
    else:
        await message.answer(
            f"❌ User ID <code>{target_user_id}</code> topilmadi.\n"
            f"Foydalanuvchi avval botni ishlatishi kerak."
        )


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, bot: Bot, db_pool):
    """Send a message to all users: /broadcast <message text>"""
    if not is_admin(message.from_user.id):
        return

    text = message.text.replace("/broadcast", "", 1).strip()
    if not text:
        await message.answer(
            "📌 <b>Foydalanish:</b>\n"
            "<code>/broadcast Xabar matni</code>"
        )
        return

    user_ids = await get_all_user_ids(db_pool)

    success = 0
    failed = 0

    status_msg = await message.answer(
        f"📤 <b>Broadcast boshlanmoqda...</b>\n"
        f"👥 Jami: {len(user_ids)} foydalanuvchi"
    )

    broadcast_text = (
        "📢 <b>Yangilik!</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{text}"
    )

    for user_id in user_ids:
        try:
            await bot.send_message(user_id, broadcast_text)
            success += 1
        except Exception:
            failed += 1

    await status_msg.edit_text(
        f"✅ <b>Broadcast yakunlandi!</b>\n\n"
        f"📤 Yuborildi: {success}\n"
        f"❌ Xatolik: {failed}\n"
        f"👥 Jami: {len(user_ids)}"
    )
