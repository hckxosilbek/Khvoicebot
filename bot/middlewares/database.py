"""Database middleware — injects db_pool and auto-registers users."""

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from bot.database.queries import get_or_create_user


class DatabaseMiddleware(BaseMiddleware):
    """Injects db_pool into handler data and auto-registers new users."""

    def __init__(self, pool):
        self.pool = pool

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        data["db_pool"] = self.pool

        # Auto-register user
        user = data.get("event_from_user")
        if user:
            await get_or_create_user(
                self.pool,
                user.id,
                user.username or "",
                user.full_name or "",
            )

        return await handler(event, data)
