"""Vehicle management handlers."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.states import VehicleSearchStates, VehicleStates
from bot.ui.vehicles import (
    get_back_to_vehicles_keyboard,
    get_search_no_results_keyboard,
    get_vehicle_profile_keyboard,
    get_vehicles_list_keyboard,
    get_vehicles_menu_keyboard,
    get_yes_no_keyboard,
)
from bot.utils import try_edit_text
from domain.models import Vehicle, VehicleDocumentType, VehicleProfile
from domain.services import get_service_factory

router = Router()


@router.callback_query(F.data == "add_vehicle")
async def callback_add_vehicle(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle add vehicle callback."""
    await state.set_state(VehicleStates.waiting_for_brand)
    await try_edit_text(
        callback,
        "➕ <b>Добавление нового автомобиля</b>\n\nВведите <b>марку</b> автомобиля:\n\nПример: Toyota",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleStates.waiting_for_brand)
async def process_vehicle_brand(message: Message, state: FSMContext) -> None:
    """Process vehicle brand input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите марку автомобиля.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    brand = message.text.strip()
    await state.update_data(brand=brand)
    await state.set_state(VehicleStates.waiting_for_model)

    await message.answer(
        "🚗 <b>Модель автомобиля</b>\n\nВведите модель автомобиля:\n\nПример: Camry",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleStates.waiting_for_model)
async def process_vehicle_model(message: Message, state: FSMContext) -> None:
    """Process vehicle model input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите модель автомобиля.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    model = message.text.strip()
    await state.update_data(model=model)
    await state.set_state(VehicleStates.waiting_for_year)

    await message.answer(
        "📅 <b>Год выпуска</b>\n\nВведите год выпуска автомобиля:\n\nПример: 2020",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleStates.waiting_for_year)
async def process_vehicle_year(message: Message, state: FSMContext) -> None:
    """Process vehicle year input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите год выпуска.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        year = int(message.text.strip())
        if year < 1900 or year > 2030:
            raise ValueError("Некорректный год")
    except ValueError:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНекорректный год выпуска.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(year=year)
    await state.set_state(VehicleStates.waiting_for_vin)

    await message.answer(
        "🔢 <b>VIN номер</b>\n\nВведите VIN номер автомобиля:\n\nПример: 1HGBH41JXMN109186",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleStates.waiting_for_vin)
async def process_vehicle_vin(message: Message, state: FSMContext) -> None:
    """Process vehicle VIN input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите VIN номер.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    vin = message.text.strip().upper()
    if len(vin) != 17:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nVIN номер должен содержать 17 символов.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    # Проверяем уникальность VIN
    vehicle_service = await get_service_factory().get_vehicle_service()
    existing_vehicle = await vehicle_service.get_vehicle_by_vin(vin)
    if existing_vehicle:
        await message.answer(
            f"❌ <b>Ошибка</b>\n\nVIN номер <b>{vin}</b> уже существует в базе данных.\n\nВведите другой VIN номер:",
            reply_markup=get_back_to_vehicles_keyboard(),
            parse_mode="HTML",
        )
        return

    await state.update_data(vin=vin)
    await state.set_state(VehicleStates.waiting_for_license_plate)

    await message.answer(
        "🚙 <b>Госномер</b>\n\nВведите государственный номер:\n\nПример: А123БВ777",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleStates.waiting_for_license_plate)
async def process_vehicle_license_plate(message: Message, state: FSMContext) -> None:
    """Process vehicle license plate input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите госномер.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    license_plate = message.text.strip().upper()

    # Проверяем уникальность госномера
    vehicle_service = await get_service_factory().get_vehicle_service()
    existing_vehicle = await vehicle_service.get_vehicle_by_license_plate(license_plate)
    if existing_vehicle:
        await message.answer(
            f"❌ <b>Ошибка</b>\n\nГосномер <b>{license_plate}</b> уже существует в базе данных.\n\nВведите другой госномер:",
            reply_markup=get_back_to_vehicles_keyboard(),
            parse_mode="HTML",
        )
        return

    await state.update_data(license_plate=license_plate)
    await state.set_state(VehicleStates.waiting_for_purchase_price)

    await message.answer(
        "💰 <b>Стоимость покупки</b>\n\nВведите стоимость покупки автомобиля (руб.):\n\nПример: 1500000",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleStates.waiting_for_purchase_price)
async def process_vehicle_purchase_price(message: Message, state: FSMContext) -> None:
    """Process vehicle purchase price input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите стоимость покупки.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        purchase_price = float(message.text.strip())
        if purchase_price <= 0:
            raise ValueError("Стоимость должна быть больше 0")
    except ValueError:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНекорректная стоимость.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(purchase_price=purchase_price)
    await state.set_state(VehicleStates.confirm_vehicle)

    # Показываем подтверждение автомобиля
    data = await state.get_data()

    # Создаем временный объект автомобиля для отображения
    temp_vehicle = Vehicle(
        brand=data["brand"],
        model=data["model"],
        year=data["year"],
        vin=data["vin"],
        license_plate=data["license_plate"],
        purchase_price=data["purchase_price"],
    )

    confirm_text = (
        "✅ <b>Подтверждение данных автомобиля</b>\n\n"
        f"<b>Марка:</b> {temp_vehicle.brand}\n"
        f"<b>Модель:</b> {temp_vehicle.model}\n"
        f"<b>Год:</b> {temp_vehicle.year}\n"
        f"<b>VIN:</b> {temp_vehicle.vin}\n"
        f"<b>Госномер:</b> {temp_vehicle.license_plate}\n"
        f"<b>Стоимость покупки:</b> {temp_vehicle.purchase_price:,.0f} руб\n\n"
        "Сохранить автомобиль?"
    )

    await message.answer(
        confirm_text,
        reply_markup=get_yes_no_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "yes", VehicleStates.confirm_vehicle)
async def confirm_vehicle_yes(callback: CallbackQuery, state: FSMContext) -> None:
    """Confirm vehicle creation."""
    data = await state.get_data()

    # Создаем автомобиль
    vehicle = Vehicle(
        brand=data["brand"],
        model=data["model"],
        year=data["year"],
        vin=data["vin"],
        license_plate=data["license_plate"],
        purchase_price=data["purchase_price"],
    )

    try:
        # Сохраняем в базу данных
        vehicle_service = await get_service_factory().get_vehicle_service()
        vehicle_id = await vehicle_service.create_vehicle(vehicle)

        await state.clear()

        # Получаем профиль автомобиля и показываем его
        profile = await vehicle_service.get_vehicle_profile(vehicle_id)
        if profile:
            await show_vehicle_profile(callback, profile)
        else:
            await try_edit_text(
                callback,
                "❌ <b>Ошибка</b>\n\nНе удалось загрузить профиль автомобиля.",
                reply_markup=get_vehicles_menu_keyboard(),
                parse_mode="HTML",
            )
    except ValueError as e:
        # Обрабатываем ошибку дублирования VIN или госномера
        await try_edit_text(
            callback,
            f"❌ <b>Ошибка создания автомобиля</b>\n\n{e}\n\nВыберите действие:",
            reply_markup=get_vehicles_menu_keyboard(),
            parse_mode="HTML",
        )

    await callback.answer()


@router.callback_query(F.data == "no", VehicleStates.confirm_vehicle)
async def confirm_vehicle_no(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel vehicle creation."""
    await state.clear()
    await try_edit_text(
        callback,
        "❌ <b>Создание автомобиля отменено</b>\n\nВыберите действие:",
        reply_markup=get_vehicles_menu_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "back_to_vehicles")
async def callback_back_to_vehicles(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle back to vehicles menu callback."""
    await state.clear()
    await try_edit_text(
        callback,
        "🚗 <b>Управление автомобилями</b>\n\nВыберите действие:",
        reply_markup=get_vehicles_menu_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "list_vehicles")
async def callback_list_vehicles(callback: CallbackQuery) -> None:
    """Handle list vehicles callback."""
    vehicle_service = await get_service_factory().get_vehicle_service()
    vehicles = await vehicle_service.get_all_vehicles()

    if not vehicles:
        await try_edit_text(
            callback,
            "📋 <b>Список автомобилей</b>\n\n"
            "🏠 Гараж | 🚗 В аренде | 💰 Продан | 🔧 Ремонт\n\n"
            "Автомобили не найдены.\nДобавьте первый автомобиль!",
            reply_markup=get_vehicles_menu_keyboard(),
        )
    else:
        await try_edit_text(
            callback,
            f"📋 <b>Список автомобилей</b>\n\n"
            f"🏠 Гараж | 🚗 В аренде | 💰 Продан | 🔧 Ремонт\n\n"
            f"Найдено автомобилей: {len(vehicles)}\n\nВыберите автомобиль:",
            reply_markup=get_vehicles_list_keyboard(vehicles),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("vehicle_profile_"))
async def callback_vehicle_profile(callback: CallbackQuery) -> None:
    """Handle vehicle profile callback."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    vehicle_id = int(callback.data.split("_")[-1])

    vehicle_service = await get_service_factory().get_vehicle_service()
    profile = await vehicle_service.get_vehicle_profile(vehicle_id)

    if not profile:
        await try_edit_text(
            callback,
            "❌ <b>Ошибка</b>\n\nАвтомобиль не найден.",
            reply_markup=get_vehicles_menu_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()
        return

    await show_vehicle_profile(callback, profile)


async def show_vehicle_profile(callback: CallbackQuery, profile: VehicleProfile) -> None:
    """Show vehicle profile."""
    # Проверяем наличие документов
    vehicle_document_service = await get_service_factory().get_vehicle_document_service()

    has_pts = await vehicle_document_service.has_document_type(profile.id, VehicleDocumentType.PTS)
    has_sts = await vehicle_document_service.has_document_type(profile.id, VehicleDocumentType.STS)
    has_dkp = await vehicle_document_service.has_document_type(profile.id, VehicleDocumentType.DKP)

    # Формируем текст профиля
    profile_text = (
        f"🚗 <b>Профиль автомобиля</b>\n\n"
        f"<b>Марка:</b> {profile.brand}\n"
        f"<b>Модель:</b> {profile.model}\n"
        f"<b>Год:</b> {profile.year}\n"
        f"<b>VIN:</b> {profile.vin}\n"
        f"<b>Госномер:</b> {profile.license_plate}\n"
        f"<b>Стоимость покупки:</b> {profile.purchase_price:,.0f} руб\n"
        f"<b>Дата добавления:</b> {profile.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
    )

    # Добавляем информацию о документах
    documents_info = []
    if has_pts:
        documents_info.append("✅ ПТС")
    if has_sts:
        documents_info.append("✅ СТС")
    if has_dkp:
        documents_info.append("✅ ДКП")

    if documents_info:
        profile_text += f"<b>Документы:</b> {', '.join(documents_info)}\n\n"

    await try_edit_text(
        callback,
        profile_text,
        reply_markup=get_vehicle_profile_keyboard(profile.id, has_pts, has_sts, has_dkp),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "search_vehicle")
async def callback_search_vehicle(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle search vehicle callback."""
    await state.set_state(VehicleSearchStates.waiting_for_search_query)
    await try_edit_text(
        callback,
        "🔍 <b>Поиск автомобиля</b>\n\nВведите марку, модель или госномер автомобиля:\n\nПример: Toyota\nПример: Camry\nПример: А123БВ777",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleSearchStates.waiting_for_search_query)
async def process_search_query(message: Message, state: FSMContext) -> None:
    """Process vehicle search query."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите поисковый запрос.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    search_query = message.text.strip()
    await state.clear()

    vehicle_service = await get_service_factory().get_vehicle_service()
    vehicles = await vehicle_service.search_vehicles(search_query)

    if not vehicles:
        await message.answer(
            f'🔍 <b>Результаты поиска</b>\n\nПо запросу <b>"{search_query}"</b> автомобили не найдены.\n\nПопробуйте изменить поисковый запрос:',
            reply_markup=get_search_no_results_keyboard(),
            parse_mode="HTML",
        )
    else:
        await message.answer(
            f'🔍 <b>Результаты поиска</b>\n\nПо запросу <b>"{search_query}"</b> найдено автомобилей: {len(vehicles)}\n\nВыберите автомобиль:',
            reply_markup=get_vehicles_list_keyboard(vehicles),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith("vehicles_page_"))
async def callback_vehicles_page(callback: CallbackQuery) -> None:
    """Handle vehicles pagination."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    page = int(callback.data.split("_")[-1])

    vehicle_service = await get_service_factory().get_vehicle_service()
    vehicles = await vehicle_service.get_all_vehicles()

    await try_edit_text(
        callback,
        f"📋 <b>Список автомобилей</b>\n\nНайдено автомобилей: {len(vehicles)}\n\nВыберите автомобиль:",
        reply_markup=get_vehicles_list_keyboard(vehicles, page),
    )
    await callback.answer()


@router.callback_query(F.data == "back_to_vehicles_list")
async def callback_back_to_vehicles_list(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle back to vehicles list callback."""
    await state.clear()
    vehicle_service = await get_service_factory().get_vehicle_service()
    vehicles = await vehicle_service.get_all_vehicles()

    await try_edit_text(
        callback,
        f"📋 <b>Список автомобилей</b>\n\nНайдено автомобилей: {len(vehicles)}\n\nВыберите автомобиль:",
        reply_markup=get_vehicles_list_keyboard(vehicles),
    )
    await callback.answer()
