import hashlib
try:
    import _hashlib
    # OpenSSL md5 funksiyasini usedforsecurity argumentini inkor qiladigan qilib qayta yozamiz
    orig_openssl_md5 = _hashlib.openssl_md5
    def patched_openssl_md5(*args, **kwargs):
        kwargs.pop('usedforsecurity', None)
        return orig_openssl_md5(*args, **kwargs)
    _hashlib.openssl_md5 = patched_openssl_md5
except ImportError:
    pass
"""Voice-to-Text Intelligent AI System — Entry Point.

Run with: python -m bot
"""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot.config import config
from bot.database.connection import create_pool, init_tables, close_pool
from bot.middlewares.throttling import ThrottlingMiddleware
from bot.middlewares.database import DatabaseMiddleware
from bot.handlers import start, media, callback, admin


async def main():
    """Initialize and start the bot."""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        stream=sys.stdout,
    )
    logger = logging.getLogger(__name__)

    # Validate config
    if not config.bot_token:
        logger.error("BOT_TOKEN is not set! Please configure .env file.")
        return

    if not config.groq_api_key:
        logger.warning("GROQ_API_KEY is not set — transcription won't work.")

    if not config.openai_api_key:
        logger.warning("OPENAI_API_KEY is not set — post-processing won't work.")

    # Initialize database
    logger.info("Connecting to database...")
    pool = await create_pool()
    await init_tables(pool)
    logger.info("Database initialized successfully.")

    # Create bot and dispatcher
    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # Register middlewares
    dp.message.middleware(ThrottlingMiddleware(rate_limit=3.0))
    dp.update.middleware(DatabaseMiddleware(pool))

    # Register handlers (order matters — more specific first)
    dp.include_router(start.router)
    dp.include_router(media.router)
    dp.include_router(callback.router)
    dp.include_router(admin.router)

    # Start polling
    logger.info("🚀 Bot is starting...")
    try:
        await dp.start_polling(bot)
    finally:
        logger.info("Shutting down...")
        await close_pool(pool)
        await bot.session.close()
        logger.info("Bot stopped.")


if __name__ == "__main__":
    asyncio.run(main())
