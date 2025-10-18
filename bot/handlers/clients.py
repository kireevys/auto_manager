"""Clients management handlers."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards import get_main_menu_keyboard
from bot.states import ClientSearchStates, ClientStates
from bot.ui.clients import (
    get_back_to_clients_keyboard,
    get_clients_list_keyboard,
    get_clients_menu_keyboard,
    get_duplicate_phone_keyboard,
    get_search_no_results_keyboard,
    get_skip_or_back_keyboard,
    get_yes_no_keyboard,
)
from bot.utils import try_edit_text
from bot.views.clients import show_client_profile
from domain.models import Client, Phone, get_full_name
from domain.services import get_service_factory

router = Router()


@router.callback_query(F.data == "add_client")
async def callback_add_client(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle add client callback."""
    await state.set_state(ClientStates.waiting_for_full_name)
    await try_edit_text(
        callback,
        "➕ <b>Добавление нового клиента</b>\n\nВведите <b>полное ФИО</b> клиента:\n\nПример: Иванов Иван Иванович\nПример: Петров Петр",
        reply_markup=get_back_to_clients_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(ClientStates.waiting_for_full_name)
async def process_client_full_name(message: Message, state: FSMContext) -> None:
    """Process client full name input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    full_name = message.text.strip()
    if len(full_name) < 3:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nФИО должно содержать минимум 3 символа.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    name_parts = full_name.split()

    if len(name_parts) < 2:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nВведите минимум имя и фамилию.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(
        last_name=name_parts[0],
        first_name=name_parts[1],
        middle_name=name_parts[2] if len(name_parts) > 2 else None,
    )

    await state.set_state(ClientStates.waiting_for_email)

    await message.answer(
        "📧 <b>Email адрес</b>\n\nВведите email адрес (необязательно):\n\nПример: ivan@example.com",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.message(ClientStates.waiting_for_phone)
async def process_client_phone(message: Message, state: FSMContext) -> None:
    """Process client phone input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    phone_input = message.text.strip()

    try:
        # Создаем объект Phone с валидацией
        phone = Phone(phone_input)
        await state.update_data(phone=phone)
    except ValueError as e:
        await message.answer(
            f"❌ <b>Ошибка</b>\n\n{e}\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return
    await state.set_state(ClientStates.confirm_client)

    # Показываем подтверждение клиента
    data = await state.get_data()

    # Создаем временный объект клиента для отображения
    temp_client = Client(
        first_name=data["first_name"],
        last_name=data["last_name"],
        middle_name=data.get("middle_name"),
        phone=data["phone"],
        email=data.get("email"),
        telegram_username=data.get("telegram_username"),
    )

    confirm_text = (
        "✅ <b>Подтверждение данных клиента</b>\n\n"
        f"<b>ФИО:</b> {get_full_name(temp_client)}\n"
        f"<b>Телефон:</b> {str(temp_client.phone)}\n"
        f"<b>Email:</b> {temp_client.email or 'Не указан'}\n"
        f"<b>Telegram:</b> {temp_client.telegram_username or 'Не указан'}\n\n"
        "Сохранить клиента?"
    )

    await message.answer(
        confirm_text,
        reply_markup=get_yes_no_keyboard(),
        parse_mode="HTML",
    )


@router.message(ClientStates.waiting_for_email)
async def process_client_email(message: Message, state: FSMContext) -> None:
    """Process client email input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    email: str | None = message.text.strip()

    if email == "/skip":
        email = None
    elif email and ("@" not in email or "." not in email):
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНекорректный email адрес.\nПопробуйте еще раз или отправьте /skip:",
            parse_mode="HTML",
        )
        return

    await state.update_data(email=email)
    await state.set_state(ClientStates.waiting_for_telegram)

    await message.answer(
        "📱 <b>Telegram</b>\n\nВведите username в Telegram:\n\nПример: @ivan_ivanov",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.message(ClientStates.waiting_for_telegram)
async def process_client_telegram(message: Message, state: FSMContext) -> None:
    """Process client telegram input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    telegram_username: str | None = message.text.strip()

    if telegram_username == "/skip":
        telegram_username = None
    elif telegram_username and not telegram_username.startswith("@"):
        telegram_username = f"@{telegram_username}"

    await state.update_data(telegram_username=telegram_username)
    await state.set_state(ClientStates.waiting_for_phone)

    await message.answer(
        "📱 <b>Контактный телефон</b>\n\nВведите номер телефона:\n\nПример: +7 (999) 123-45-67",
        reply_markup=get_back_to_clients_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "yes", ClientStates.confirm_client)
async def confirm_client_yes(callback: CallbackQuery, state: FSMContext) -> None:
    """Confirm client creation."""
    data = await state.get_data()

    # Создаем клиента
    client = Client(
        first_name=data["first_name"],
        last_name=data["last_name"],
        middle_name=data.get("middle_name"),
        phone=data["phone"],
        email=data.get("email"),
        telegram_username=data.get("telegram_username"),
    )

    try:
        # Сохраняем в базу данных
        client_service = await get_service_factory().get_client_service()
        client_id = await client_service.create_client(client)

        await state.clear()

        # Получаем профиль клиента и показываем его
        profile = await client_service.get_client_profile(client_id)
        if profile:
            await show_client_profile(callback, profile)
        else:
            await try_edit_text(
                callback,
                "❌ <b>Ошибка</b>\n\nНе удалось загрузить профиль клиента.",
                reply_markup=get_clients_menu_keyboard(),
                parse_mode="HTML",
            )
    except ValueError as e:
        # Обрабатываем ошибку дублирования номера телефона
        await try_edit_text(
            callback,
            f"❌ <b>Ошибка создания клиента</b>\n\n{e}\n\nВыберите действие:",
            reply_markup=get_duplicate_phone_keyboard(),
        )
        # Переходим в состояние выбора действия при дублировании номера
        await state.set_state(ClientStates.duplicate_phone_action)

    await callback.answer()


@router.callback_query(F.data == "change_phone", ClientStates.duplicate_phone_action)
async def callback_change_phone(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle change phone callback."""
    await state.set_state(ClientStates.waiting_for_phone)
    await try_edit_text(
        callback,
        "📱 <b>Новый номер телефона</b>\n\nВведите новый номер телефона:\n\nПример: +7 (999) 123-45-67\nПример: 8 999 123 45 67",
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "skip")
async def callback_skip(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle skip callback."""
    current_state = await state.get_state()

    if current_state == ClientStates.waiting_for_email:
        await state.update_data(email=None)
        await state.set_state(ClientStates.waiting_for_telegram)
        await try_edit_text(
            callback,
            "📱 <b>Telegram</b>\n\nВведите username в Telegram:\n\nПример: @ivan_ivanov",
            reply_markup=get_skip_or_back_keyboard(),
            parse_mode="HTML",
        )
    elif current_state == ClientStates.waiting_for_telegram:
        await state.update_data(telegram_username=None)
        await state.set_state(ClientStates.waiting_for_phone)
        await try_edit_text(
            callback,
            "📱 <b>Контактный телефон</b>\n\nВведите номер телефона:\n\nПример: +7 (999) 123-45-67",
            reply_markup=get_back_to_clients_keyboard(),
            parse_mode="HTML",
        )

    await callback.answer()


@router.callback_query(F.data == "back_to_clients")
async def callback_back_to_clients(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle back to clients menu callback."""
    await state.clear()
    await try_edit_text(
        callback,
        "👥 <b>Управление клиентами</b>\n\nВыберите действие:",
        reply_markup=get_clients_menu_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "no", ClientStates.confirm_client)
async def confirm_client_no(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel client creation."""
    await state.clear()
    await try_edit_text(
        callback,
        "❌ <b>Создание клиента отменено</b>\n\nВыберите действие:",
        reply_markup=get_clients_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "list_clients")
async def callback_list_clients(callback: CallbackQuery) -> None:
    """Handle list clients callback."""
    client_service = await get_service_factory().get_client_service()
    clients = await client_service.get_all_clients()

    if not clients:
        await try_edit_text(
            callback,
            "📋 <b>Список клиентов</b>\n\nКлиенты не найдены.\nДобавьте первого клиента!",
            reply_markup=get_clients_menu_keyboard(),
        )
    else:
        await try_edit_text(
            callback,
            f"📋 <b>Список клиентов</b>\n\nНайдено клиентов: {len(clients)}\n\nВыберите клиента:",
            reply_markup=get_clients_list_keyboard(clients),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("clients_page_"))
async def callback_clients_page(callback: CallbackQuery) -> None:
    """Handle clients pagination."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    page = int(callback.data.split("_")[-1])

    client_service = await get_service_factory().get_client_service()
    clients = await client_service.get_all_clients()

    await try_edit_text(
        callback,
        f"📋 <b>Список клиентов</b>\n\nНайдено клиентов: {len(clients)}\nСтраница {page + 1}\n\nВыберите клиента:",
        reply_markup=get_clients_list_keyboard(clients, page),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("client_profile_"))
async def callback_client_profile(callback: CallbackQuery) -> None:
    """Handle client profile callback."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    client_id = int(callback.data.split("_")[-1])
    client_service = await get_service_factory().get_client_service()
    profile = await client_service.get_client_profile(client_id)

    if not profile:
        await try_edit_text(
            callback,
            "❌ <b>Ошибка</b>\n\nКлиент не найден.",
            reply_markup=get_clients_menu_keyboard(),
        )
        await callback.answer()
        return

    await show_client_profile(callback, profile)


@router.callback_query(F.data == "back_to_clients_list")
async def callback_back_to_clients_list(callback: CallbackQuery) -> None:
    """Handle back to clients list callback."""
    client_service = await get_service_factory().get_client_service()
    clients = await client_service.get_all_clients()

    await try_edit_text(
        callback,
        f"📋 <b>Список клиентов</b>\n\nНайдено клиентов: {len(clients)}\n\nВыберите клиента:",
        reply_markup=get_clients_list_keyboard(clients),
    )
    await callback.answer()


@router.callback_query(F.data == "back_to_main")
async def callback_back_to_main(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle back to main menu callback."""
    await state.clear()

    welcome_text = (
        "🚗 <b>Auto Manager Bot</b>\n\n"
        "Добро пожаловать в систему управления договорами аренды автомобилей с выкупом!\n\n"
        "Возможности бота:\n"
        "• 👥 Управление клиентами\n\n"
    )

    match callback.message:
        case Message() as message:
            await message.edit_text(
                welcome_text,
                reply_markup=None,
                parse_mode="HTML",
            )
            await message.answer("Выберите действие", reply_markup=get_main_menu_keyboard())
        case _:
            pass  # InaccessibleMessage или None - ничего не делаем
    await callback.answer()


@router.callback_query(F.data == "search_client")
async def callback_search_client(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle search client callback."""
    await state.set_state(ClientSearchStates.waiting_for_search_query)
    await try_edit_text(
        callback,
        "🔍 <b>Поиск клиента</b>\n\nВведите фамилию клиента для поиска:\n\nПример: Иванов",
    )
    await callback.answer()


@router.message(ClientSearchStates.waiting_for_search_query)
async def process_search_query(message: Message, state: FSMContext) -> None:
    """Process search query input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите фамилию клиента.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    search_query = message.text.strip()
    if len(search_query) < 2:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nФамилия должна содержать минимум 2 символа.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    # Выполняем поиск
    client_service = await get_service_factory().get_client_service()
    clients = await client_service.search_clients(search_query)

    await state.clear()

    if not clients:
        await message.answer(
            f'🔍 <b>Результаты поиска</b>\n\nПо запросу <b>"{search_query}"</b> клиенты не найдены.\n\nПопробуйте изменить поисковый запрос:',
            reply_markup=get_search_no_results_keyboard(),
            parse_mode="HTML",
        )
    else:
        await message.answer(
            f'🔍 <b>Результаты поиска</b>\n\nПо запросу <b>"{search_query}"</b> найдено клиентов: {len(clients)}\n\nВыберите клиента:',
            reply_markup=get_clients_list_keyboard(clients),
            parse_mode="HTML",
        )
