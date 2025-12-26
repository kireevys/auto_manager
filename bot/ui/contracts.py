"""Contract-specific UI components."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def get_contract_client_selection_keyboard(clients: list, page: int = 0, page_size: int = 10) -> InlineKeyboardMarkup:
    """Get client selection keyboard for contracts with pagination."""
    start_idx = page * page_size
    end_idx = start_idx + page_size
    page_clients = clients[start_idx:end_idx]

    keyboard_buttons = []

    # Добавляем клиентов
    for client in page_clients:
        keyboard_buttons.append(
            [
                InlineKeyboardButton(
                    text=f"👤 {client.get_full_name()}",
                    callback_data=f"contract_select_client_{client.id}",
                )
            ]
        )

    # Добавляем навигацию
    if len(clients) > page_size:
        nav_buttons = []

        if page > 0:
            nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"contract_clients_page_{page - 1}"))

        if end_idx < len(clients):
            nav_buttons.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"contract_clients_page_{page + 1}"))

        if nav_buttons:
            keyboard_buttons.append(nav_buttons)

    # Добавляем кнопку "Назад к меню"
    keyboard_buttons.append([InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_main")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)


def get_contract_vehicle_selection_keyboard(vehicles: list, page: int = 0, page_size: int = 10) -> InlineKeyboardMarkup:
    """Get vehicle selection keyboard for contracts with pagination."""
    start_idx = page * page_size
    end_idx = start_idx + page_size
    page_vehicles = vehicles[start_idx:end_idx]

    keyboard_buttons = []

    # Добавляем автомобили
    for vehicle in page_vehicles:
        keyboard_buttons.append(
            [
                InlineKeyboardButton(
                    text=f"🚗 {vehicle.brand} {vehicle.model} ({vehicle.license_plate})",
                    callback_data=f"contract_select_vehicle_{vehicle.id}",
                )
            ]
        )

    # Добавляем навигацию
    if len(vehicles) > page_size:
        nav_buttons = []

        if page > 0:
            nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"contract_vehicles_page_{page - 1}"))

        if end_idx < len(vehicles):
            nav_buttons.append(
                InlineKeyboardButton(text="Вперед ➡️", callback_data=f"contract_vehicles_page_{page + 1}")
            )

        if nav_buttons:
            keyboard_buttons.append(nav_buttons)

    # Добавляем кнопку "Назад к меню"
    keyboard_buttons.append([InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_main")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)


def get_contract_confirmation_keyboard() -> InlineKeyboardMarkup:
    """Get contract confirmation keyboard."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Подтвердить", callback_data="contract_confirm_yes"),
                InlineKeyboardButton(text="❌ Отменить", callback_data="contract_confirm_no"),
            ],
            [InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_main")],
        ]
    )


def get_contract_search_options_keyboard() -> InlineKeyboardMarkup:
    """Get contract search options keyboard."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📋 Выбрать клиента из списка", callback_data="contract_select_from_list")],
            [InlineKeyboardButton(text="🔍 Найти клиента", callback_data="contract_search_client")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_main")],
        ]
    )
