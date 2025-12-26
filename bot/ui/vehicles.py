"""Vehicle-specific UI components."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from domain.models import Vehicle, VehicleStatus


def get_vehicles_menu_keyboard() -> InlineKeyboardMarkup:
    """Get vehicles management keyboard."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить автомобиль", callback_data="add_vehicle")],
            [InlineKeyboardButton(text="📋 Список автомобилей", callback_data="list_vehicles")],
            [InlineKeyboardButton(text="🔍 Найти автомобиль", callback_data="search_vehicle")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_main")],
        ]
    )
    return keyboard


def get_vehicles_list_keyboard(vehicles: list[Vehicle], page: int = 0, page_size: int = 10) -> InlineKeyboardMarkup:
    """Get vehicles list keyboard with pagination."""
    start_idx = page * page_size
    end_idx = start_idx + page_size
    page_vehicles = vehicles[start_idx:end_idx]

    keyboard_buttons = []

    # Добавляем автомобили
    for vehicle in page_vehicles:
        # Определяем эмодзи статуса
        status_emoji = {
            VehicleStatus.GARAGE: "🏠",
            VehicleStatus.RENTED: "🚗",
            VehicleStatus.SOLD: "💰",
            VehicleStatus.REPAIR: "🔧",
        }.get(vehicle.status, "❓")

        keyboard_buttons.append(
            [
                InlineKeyboardButton(
                    text=f"{status_emoji} {vehicle.brand} {vehicle.model} ({vehicle.license_plate})",
                    callback_data=f"vehicle_profile_{vehicle.id}",
                )
            ]
        )

    # Добавляем навигацию
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"vehicles_page_{page - 1}"))

    if end_idx < len(vehicles):
        nav_buttons.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"vehicles_page_{page + 1}"))

    if nav_buttons:
        keyboard_buttons.append(nav_buttons)

    # Кнопка "Назад к меню"
    keyboard_buttons.append([InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_vehicles")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)


def get_vehicle_profile_keyboard(
    vehicle_id: int, has_pts: bool = False, has_sts: bool = False, has_dkp: bool = False
) -> InlineKeyboardMarkup:
    """Get vehicle profile keyboard."""
    keyboard_buttons = []

    # Кнопки для документов
    if not has_pts:
        keyboard_buttons.append([InlineKeyboardButton(text="📋 Добавить ПТС", callback_data=f"add_pts_{vehicle_id}")])
    if not has_sts:
        keyboard_buttons.append([InlineKeyboardButton(text="📄 Добавить СТС", callback_data=f"add_sts_{vehicle_id}")])
    if not has_dkp:
        keyboard_buttons.append([InlineKeyboardButton(text="📝 Добавить ДКП", callback_data=f"add_dkp_{vehicle_id}")])

    # Кнопка создания договора
    keyboard_buttons.append(
        [InlineKeyboardButton(text="📄 Создать договор", callback_data=f"create_contract_{vehicle_id}")]
    )

    # Кнопка назад
    keyboard_buttons.append([InlineKeyboardButton(text="⬅️ Назад к списку", callback_data="back_to_vehicles_list")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)


def get_search_no_results_keyboard() -> InlineKeyboardMarkup:
    """Get keyboard for search with no results."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔍 Найти автомобиль", callback_data="search_vehicle")],
            [InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_vehicles")],
        ]
    )
    return keyboard


def get_back_to_vehicles_keyboard() -> InlineKeyboardMarkup:
    """Get keyboard with back to vehicles menu button."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад к меню", callback_data="back_to_vehicles")],
        ]
    )
    return keyboard


def get_skip_or_back_keyboard() -> InlineKeyboardMarkup:
    """Get keyboard with autofill and back buttons."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Автозаполнение", callback_data="autofill_field")],
            [InlineKeyboardButton(text="⬅️ Назад к автомобилям", callback_data="back_to_vehicles")],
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
