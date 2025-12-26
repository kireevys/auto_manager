"""Utility functions for bot handlers."""

import datetime
import random
import string
from typing import Any

import orjson
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message


def json_default(o: Any) -> Any:
    match o:
        case datetime.date():
            return o.isoformat()
        case datetime.datetime():
            return o.isoformat()
        case set():
            return list(o)
        case frozenset():
            return list(o)
        case _:
            raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")


def json_dumps(obj: Any) -> str:
    """JSON dumps with custom serialization for common types."""
    return orjson.dumps(obj, default=json_default).decode("utf-8")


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


def generate_contract_number() -> str:
    """Generate contract number in format d{date}{random(5)}."""
    today = datetime.date.today()
    date_str = today.strftime("%Y%m%d")
    random_suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
    return f"d{date_str}{random_suffix}"
