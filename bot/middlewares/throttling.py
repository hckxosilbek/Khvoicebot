"""Rate limiting middleware to prevent flood."""

import time
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message


class ThrottlingMiddleware(BaseMiddleware):
    """Limits how often a user can send media for processing."""

    def __init__(self, rate_limit: float = 3.0):
        self.rate_limit = rate_limit
        self.user_timestamps: Dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.from_user:
            return await handler(event, data)

        user_id = event.from_user.id
        now = time.time()
        last = self.user_timestamps.get(user_id, 0)

        if now - last < self.rate_limit:
            # Only throttle media messages, not commands
            if (
                event.voice
                or event.audio
                or event.video
                or event.video_note
                or event.document
            ):
                await event.answer(
                    "⏳ <b>Iltimos, biroz kuting...</b>\n\n"
                    "Oldingi faylingiz hali qayta ishlanmoqda."
                )
                return

        self.user_timestamps[user_id] = now
        return await handler(event, data)
