"""Progress bar animation for media processing stages."""

from enum import Enum

from aiogram.types import Message


class ProcessingStage(Enum):
    """Stages of the media processing pipeline."""

    DOWNLOADING = "downloading"
    CONVERTING = "converting"
    TRANSCRIBING = "transcribing"
    POST_PROCESSING = "post_processing"
    FORMATTING = "formatting"
    COMPLETE = "complete"
    ERROR = "error"


# Configuration for each stage
STAGE_CONFIG = {
    ProcessingStage.DOWNLOADING: {
        "emoji": "⏳",
        "title": "Yuklanmoqda",
        "description": "Fayl serverga yuklanmoqda...",
        "progress": 1,
    },
    ProcessingStage.CONVERTING: {
        "emoji": "🔄",
        "title": "Konvertatsiya",
        "description": "Audio format tayyorlanmoqda...",
        "progress": 2,
    },
    ProcessingStage.TRANSCRIBING: {
        "emoji": "🧠",
        "title": "AI Transkripsiya",
        "description": "Sun'iy intellekt nutqni tahlil qilmoqda...",
        "progress": 3,
    },
    ProcessingStage.POST_PROCESSING: {
        "emoji": "✨",
        "title": "Tahrirlash",
        "description": "Matn sifati yaxshilanmoqda...",
        "progress": 4,
    },
    ProcessingStage.FORMATTING: {
        "emoji": "📄",
        "title": "Tayyorlanmoqda",
        "description": "Natija tayyorlanmoqda...",
        "progress": 5,
    },
    ProcessingStage.COMPLETE: {
        "emoji": "✅",
        "title": "Tayyor!",
        "description": "Transkripsiya muvaffaqiyatli yakunlandi.",
        "progress": 5,
    },
    ProcessingStage.ERROR: {
        "emoji": "❌",
        "title": "Xatolik",
        "description": "Qayta ishlashda xatolik yuz berdi.",
        "progress": 0,
    },
}

TOTAL_STEPS = 5


def _build_progress_bar(current: int, total: int = TOTAL_STEPS) -> str:
    """Build a visual progress bar string."""
    filled = min(current, total)
    bar_filled = "▓" * (filled * 2)
    bar_empty = "░" * ((total - filled) * 2)
    percentage = int((filled / total) * 100)
    return f"{bar_filled}{bar_empty} {percentage}%"


def build_progress_message(
    stage: ProcessingStage, extra_info: str = ""
) -> str:
    """Build a formatted progress message for a given stage."""
    cfg = STAGE_CONFIG[stage]
    progress_bar = _build_progress_bar(cfg["progress"])

    lines = [
        f"{cfg['emoji']} <b>{cfg['title']}</b>",
        "",
        f"<code>{progress_bar}</code>",
        "",
        f"💬 {cfg['description']}",
    ]

    if extra_info:
        lines.append(f"\n📎 {extra_info}")

    return "\n".join(lines)


async def update_progress(
    message: Message, stage: ProcessingStage, extra_info: str = ""
):
    """Update an existing message with new progress information."""
    text = build_progress_message(stage, extra_info)
    try:
        await message.edit_text(text)
    except Exception:
        # Message might not have changed or was deleted
        pass
