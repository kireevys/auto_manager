"""Admin middleware for checking user permissions."""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from config import config

logger = logging.getLogger(__name__)


class AdminMiddleware(BaseMiddleware):
    """Middleware to check if user is admin."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        """Check admin permissions before processing handler."""

        # Get user ID from different event types
        user_id = None
        match event:
            case Message() if event.from_user:
                user_id = event.from_user.id
            case CallbackQuery() if event.from_user:
                user_id = event.from_user.id
            case _:
                user_id = None

        # Check if user is admin
        if user_id and not config.is_admin(user_id):
            logger.info(f"{user_id} is not admin")
            if isinstance(event, Message):
                await event.answer(
                    f"❌ У вас {user_id} нет прав для использования этого бота.\nОбратитесь к администратору.",
                )
            elif isinstance(event, CallbackQuery):
                await event.answer(
                    "❌ У вас нет прав для использования этого бота.",
                    show_alert=True,
                )
            return

        # If user is admin, proceed with handler
        return await handler(event, data)
