from __future__ import annotations
"""Text formatting utilities for Telegram messages."""

import re


def escape_html(text: str) -> str:
    """Escape HTML special characters for Telegram HTML parse mode."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def split_long_text(text: str, max_length: int = 4000) -> list[str]:
    """Split text into chunks that fit Telegram's message size limit.

    Tries paragraph boundaries first, then sentence boundaries.
    """
    if len(text) <= max_length:
        return [text]

    chunks = []
    current_chunk = ""

    # Split by double newlines (paragraphs)
    paragraphs = text.split("\n\n")

    for para in paragraphs:
        if len(current_chunk) + len(para) + 2 <= max_length:
            current_chunk += ("\n\n" if current_chunk else "") + para
        else:
            if current_chunk:
                chunks.append(current_chunk)

            # If a single paragraph is too long, split by sentences
            if len(para) > max_length:
                sentences = re.split(r"(?<=[.!?])\s+", para)
                current_chunk = ""
                for sentence in sentences:
                    if len(current_chunk) + len(sentence) + 1 <= max_length:
                        current_chunk += (" " if current_chunk else "") + sentence
                    else:
                        if current_chunk:
                            chunks.append(current_chunk)
                        # If even a sentence is too long, hard-split
                        if len(sentence) > max_length:
                            for i in range(0, len(sentence), max_length):
                                chunks.append(sentence[i : i + max_length])
                            current_chunk = ""
                        else:
                            current_chunk = sentence
            else:
                current_chunk = para

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def format_duration(seconds: int) -> str:
    """Format seconds into human-readable Uzbek duration string."""
    if seconds < 0:
        seconds = 0

    if seconds < 60:
        return f"{seconds} soniya"

    minutes = seconds // 60
    remaining_seconds = seconds % 60

    if minutes < 60:
        if remaining_seconds:
            return f"{minutes} daqiqa {remaining_seconds} soniya"
        return f"{minutes} daqiqa"

    hours = minutes // 60
    remaining_minutes = minutes % 60

    parts = [f"{hours} soat"]
    if remaining_minutes:
        parts.append(f"{remaining_minutes} daqiqa")

    return " ".join(parts)


def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
