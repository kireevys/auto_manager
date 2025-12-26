"""Client-specific UI components."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from domain.models import Client


def get_clients_menu_keyboard() -> InlineKeyboardMarkup:
    """Get clients management keyboard."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить клиента", callback_data="add_client")],
            [InlineKeyboardButton(text="📋 Список клиентов", callback_data="list_clients")],
            [InlineKeyboardButton(text="🔍 Найти клиента", callback_data="search_client")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_main")],
        ]
    )
    return keyboard


def get_clients_list_keyboard(clients: list[Client], page: int = 0, page_size: int = 10) -> InlineKeyboardMarkup:
    """Get clients list keyboard with pagination."""
    start_idx = page * page_size
    end_idx = start_idx + page_size
    page_clients = clients[start_idx:end_idx]

    keyboard_buttons = []

    # Добавляем клиентов
    for client in page_clients:
        keyboard_buttons.append(
            [InlineKeyboardButton(text=f"👤 {client.get_full_name()}", callback_data=f"client_profile_{client.id}")]
        )

    # Добавляем навигацию
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"clients_page_{page - 1}"))

    if end_idx < len(clients):
        nav_buttons.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"clients_page_{page + 1}"))

    if nav_buttons:
        keyboard_buttons.append(nav_buttons)

    # Кнопка "Назад к меню"
    keyboard_buttons.append([InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_clients")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)


def get_client_profile_keyboard(
    client_id: int, has_passport: bool = False, has_driver_license: bool = False
) -> InlineKeyboardMarkup:
    """Get client profile keyboard."""
    keyboard_buttons = []

    # Кнопки документов
    if not has_passport:
        keyboard_buttons.append(
            [InlineKeyboardButton(text="📄 Добавить паспорт", callback_data=f"add_passport_{client_id}")]
        )

    if not has_driver_license:
        keyboard_buttons.append(
            [InlineKeyboardButton(text="🚗 Добавить права", callback_data=f"add_license_{client_id}")]
        )

    # Навигация
    keyboard_buttons.append([InlineKeyboardButton(text="⬅️ Назад к списку", callback_data="back_to_clients_list")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)


def get_search_no_results_keyboard() -> InlineKeyboardMarkup:
    """Get keyboard for search with no results."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔍 Найти клиента", callback_data="search_client")],
            [InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_clients")],
        ]
    )
    return keyboard


def get_back_to_clients_keyboard() -> InlineKeyboardMarkup:
    """Get keyboard with back to clients menu button."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_clients")],
        ]
    )
    return keyboard


def get_skip_or_back_keyboard() -> InlineKeyboardMarkup:
    """Get keyboard with skip and back to clients menu buttons."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⏭️ Пропустить", callback_data="skip")],
            [InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_clients")],
        ]
    )
    return keyboard


def get_duplicate_phone_keyboard() -> InlineKeyboardMarkup:
    """Get keyboard for duplicate phone number action."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📱 Ввести другой номер", callback_data="change_phone")],
            [InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_clients")],
        ]
    )
    return keyboard


def get_yes_no_keyboard() -> InlineKeyboardMarkup:
    """Get yes/no confirmation keyboard."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да", callback_data="yes"),
                InlineKeyboardButton(text="❌ Нет", callback_data="no"),
            ]
        ]
    )
    return keyboard
