"""Inline keyboards for the voice bot."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_format_keyboard(transcription_id: str = "") -> InlineKeyboardMarkup:
    """Keyboard for choosing output format after transcription."""
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="📝 Matn (Chatga)",
            callback_data=f"format:text:{transcription_id}",
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="📄 Professional PDF",
            callback_data=f"format:pdf:{transcription_id}",
        )
    )

    return builder.as_markup()


def get_premium_keyboard() -> InlineKeyboardMarkup:
    """Keyboard for premium upsell."""
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="💎 Premium haqida",
            callback_data="premium:info",
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="👨‍💻 Admin bilan bog'lanish",
            url="https://t.me/admin",
        )
    )

    return builder.as_markup()


def get_cancel_keyboard() -> InlineKeyboardMarkup:
    """Simple cancel keyboard."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="❌ Bekor qilish",
            callback_data="action:cancel",
        )
    )
    return builder.as_markup()
