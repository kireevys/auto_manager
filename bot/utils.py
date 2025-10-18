"""Utility functions for bot handlers."""

import datetime

from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message


async def try_edit_text(
    callback: CallbackQuery,
    text: str,
    parse_mode: str = "HTML",
    reply_markup: InlineKeyboardMarkup | None = None,
) -> bool:
    """
    Safely edit message text if possible.

    Args:
        callback: CallbackQuery object
        text: Text to edit message with
        parse_mode: Parse mode for the text
        reply_markup: Reply markup to set

    Returns:
        True if message was edited successfully, False otherwise
    """
    match callback.message:
        case Message() as message:
            await message.edit_text(
                text,
                parse_mode=parse_mode,
                reply_markup=reply_markup,
            )
            return True
        case _:
            # InaccessibleMessage или None - ничего не делаем
            return False


def parse_date(text: str) -> datetime.date:
    return datetime.datetime.strptime(text.strip(), "%d.%m.%Y").date()
