"""Main application entry point."""

import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.handlers import (
    clients,
    contracts,
    documents,
    start,
    vehicles,
)
from bot.handlers.vehicle_documents import dkp_router, pts_router, sts_router
from bot.middleware import AdminMiddleware
from config import config
from infrastructure.database import db_manager

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


async def on_startup() -> None:
    """Application startup tasks."""
    logger.info("Starting Auto Manager Bot...")

    # Initialize database
    await db_manager.create_tables()
    logger.info("Database tables created")

    logger.info("Bot startup completed")


async def on_shutdown() -> None:
    """Application shutdown tasks."""
    logger.info("Shutting down Auto Manager Bot...")

    # Close database connections
    await db_manager.close()
    logger.info("Database connections closed")

    logger.info("Bot shutdown completed")


@asynccontextmanager
async def lifespan() -> AsyncGenerator[None]:
    """Application lifespan context manager."""
    await on_startup()
    try:
        yield
    finally:
        await on_shutdown()


async def main() -> None:
    """Main application function."""
    async with lifespan():
        # Initialize bot and dispatcher
        bot = Bot(
            token=config.bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )

        dp = Dispatcher(storage=MemoryStorage())

        # Add admin middleware
        dp.message.middleware(AdminMiddleware())
        dp.callback_query.middleware(AdminMiddleware())

        # Register routers
        dp.include_router(start.router)
        dp.include_router(clients.router)
        dp.include_router(vehicles.router)
        dp.include_router(contracts.router)
        dp.include_router(pts_router)
        dp.include_router(sts_router)
        dp.include_router(dkp_router)
        dp.include_router(documents.router)

        logger.info("Bot is starting...")

        try:
            # Start polling
            await dp.start_polling(bot)
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        except Exception as e:
            logger.error(f"Bot error: {e}")
        finally:
            await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application stopped by user")
    except Exception as e:
        logger.error(f"Application error: {e}")
