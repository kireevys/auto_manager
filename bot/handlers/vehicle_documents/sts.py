"""STS (Свидетельство о регистрации транспортного средства) document handlers."""

import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.states import VehicleDocumentStates
from bot.ui.vehicles import get_back_to_vehicles_keyboard, get_skip_or_back_keyboard, get_yes_no_keyboard
from bot.utils import parse_date, try_edit_text
from domain.models import STS, VehicleDocument, VehicleDocumentType
from domain.services import get_service_factory

router = Router()


@router.callback_query(F.data.startswith("add_sts_"))
async def callback_add_sts(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle add STS callback."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    vehicle_id = int(callback.data.split("_")[-1])

    # Получаем данные автомобиля для автозаполнения
    vehicle_service = await get_service_factory().get_vehicle_service()
    vehicle = await vehicle_service.get_vehicle_by_id(vehicle_id)

    if not vehicle:
        await callback.answer("Ошибка: автомобиль не найден")
        return

    # Сохраняем данные автомобиля в состоянии
    await state.update_data(
        vehicle_id=vehicle_id,
        vehicle_brand=vehicle["brand"],
        vehicle_model=vehicle["model"],
        vehicle_year=vehicle["year"],
        vehicle_vin=vehicle["vin"],
        vehicle_license_plate=vehicle["license_plate"],
    )
    await state.set_state(VehicleDocumentStates.waiting_for_sts_series)

    await try_edit_text(
        callback,
        "📄 <b>Добавление СТС</b>\n\nВведите <b>серию</b> СТС (2 цифры + 2 буквы):\n\nПример: 77AA или 77 AA",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_sts_series)
async def process_sts_series(message: Message, state: FSMContext) -> None:
    """Process STS series input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите серию СТС.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    series = message.text.strip().upper()
    # Проверяем формат: 2 цифры + пробел + 2 буквы или 2 цифры + 2 буквы

    # Нормализуем ввод - добавляем пробел если его нет
    if re.match(r"^\d{2}\s?\w{2}$", series):
        # Формат: 77AA -> 77 AA
        series = series[:2] + " " + series[2:]
    else:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nСерия СТС должна быть в формате: 2 цифры + 2 буквы или 2 цифры + пробел + 2 буквы.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(sts_series=series)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_number)

    await message.answer(
        "📄 <b>Добавление СТС</b>\n\nВведите <b>номер</b> СТС (6 цифр):\n\nПример: 123456",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_sts_number)
async def process_sts_number(message: Message, state: FSMContext) -> None:
    """Process STS number input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите номер СТС.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    number = message.text.strip()
    if len(number) != 6 or not number.isdigit():
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНомер СТС должен содержать 6 цифр.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(sts_number=number)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_issued_by)

    await message.answer(
        "🏛️ <b>Кем выдан</b>\n\nВведите кем выдан СТС:\n\nПример: ГИБДД г. Москвы",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_sts_issued_by)
async def process_sts_issued_by(message: Message, state: FSMContext) -> None:
    """Process STS issued by input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите кем выдан СТС.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    issued_by = message.text.strip()
    await state.update_data(sts_issued_by=issued_by)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_issued_date)

    await message.answer(
        "📅 <b>Дата выдачи</b>\n\nВведите дату выдачи СТС:\n\nПример: 15.03.2020",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_sts_issued_date)
async def process_sts_issued_date(message: Message, state: FSMContext) -> None:
    """Process STS issued date input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите дату выдачи.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        issued_date = parse_date(message.text.strip())
    except ValueError:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНекорректная дата.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(sts_issued_date=issued_date)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_registration_date)

    await message.answer(
        "📅 <b>Дата регистрации</b>\n\nВведите дату регистрации:\n\nПример: 15.03.2020",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_sts_registration_date)
async def process_sts_registration_date(message: Message, state: FSMContext) -> None:
    """Process STS registration date input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите дату регистрации.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        registration_date = parse_date(message.text.strip())
    except ValueError:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНекорректная дата.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(sts_registration_date=registration_date)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_vehicle_mark)

    # Получаем данные автомобиля из состояния
    data = await state.get_data()
    vehicle_brand = data.get("vehicle_brand", "")

    await message.answer(
        f"🚗 <b>Марка автомобиля</b>\n\nВведите марку автомобиля:\n\nПример: Toyota\n\n<i>Автозаполнение: {vehicle_brand}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_sts_vehicle_mark)
async def autofill_sts_vehicle_mark(callback: CallbackQuery, state: FSMContext) -> None:
    """Autofill vehicle mark field with vehicle data."""
    data = await state.get_data()
    vehicle_brand = data.get("vehicle_brand", "")
    await state.update_data(sts_vehicle_mark=vehicle_brand)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_vehicle_model)

    vehicle_model = data.get("vehicle_model", "")
    await try_edit_text(
        callback,
        f"🚙 <b>Модель автомобиля</b>\n\nВведите модель автомобиля:\n\nПример: Camry\n\n<i>Автозаполнение: {vehicle_model}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_sts_vehicle_mark)
async def process_sts_vehicle_mark(message: Message, state: FSMContext) -> None:
    """Process STS vehicle mark input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите марку автомобиля.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    vehicle_mark = message.text.strip()
    await state.update_data(sts_vehicle_mark=vehicle_mark)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_vehicle_model)

    data = await state.get_data()
    vehicle_model = data.get("vehicle_model", "")

    await message.answer(
        f"🚙 <b>Модель автомобиля</b>\n\nВведите модель автомобиля:\n\nПример: Camry\n\n<i>Автозаполнение: {vehicle_model}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_sts_vehicle_model)
async def autofill_sts_vehicle_model(callback: CallbackQuery, state: FSMContext) -> None:
    """Autofill vehicle model field with vehicle data."""
    data = await state.get_data()
    vehicle_model = data.get("vehicle_model", "")
    await state.update_data(sts_vehicle_model=vehicle_model)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_year)

    vehicle_year = data.get("vehicle_year", "")
    await try_edit_text(
        callback,
        f"📅 <b>Год выпуска</b>\n\nВведите год выпуска автомобиля:\n\nПример: 2020\n\n<i>Автозаполнение: {vehicle_year}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_sts_vehicle_model)
async def process_sts_vehicle_model(message: Message, state: FSMContext) -> None:
    """Process STS vehicle model input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите модель автомобиля.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    vehicle_model = message.text.strip()
    await state.update_data(sts_vehicle_model=vehicle_model)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_year)

    data = await state.get_data()
    vehicle_year = data.get("vehicle_year", "")

    await message.answer(
        f"📅 <b>Год выпуска</b>\n\nВведите год выпуска автомобиля:\n\nПример: 2020\n\n<i>Автозаполнение: {vehicle_year}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_sts_year)
async def autofill_sts_year(callback: CallbackQuery, state: FSMContext) -> None:
    """Autofill year field with vehicle data."""
    data = await state.get_data()
    vehicle_year = data.get("vehicle_year", "")
    await state.update_data(sts_year=vehicle_year)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_vin)

    vehicle_vin = data.get("vehicle_vin", "")
    await try_edit_text(
        callback,
        f"🔢 <b>VIN номер</b>\n\nВведите VIN номер автомобиля:\n\nПример: 1HGBH41JXMN109186\n\n<i>Автозаполнение: {vehicle_vin}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_sts_year)
async def process_sts_year(message: Message, state: FSMContext) -> None:
    """Process STS year input."""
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

    await state.update_data(sts_year=year)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_vin)

    data = await state.get_data()
    vehicle_vin = data.get("vehicle_vin", "")

    await message.answer(
        f"🔢 <b>VIN номер</b>\n\nВведите VIN номер автомобиля:\n\nПример: 1HGBH41JXMN109186\n\n<i>Автозаполнение: {vehicle_vin}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_sts_vin)
async def autofill_sts_vin(callback: CallbackQuery, state: FSMContext) -> None:
    """Autofill VIN field with vehicle data."""
    data = await state.get_data()
    vehicle_vin = data.get("vehicle_vin", "")
    await state.update_data(sts_vin=vehicle_vin)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_license_plate)

    vehicle_license_plate = data.get("vehicle_license_plate", "")
    await try_edit_text(
        callback,
        f"🚙 <b>Госномер</b>\n\nВведите государственный номер:\n\nПример: А123БВ777\n\n<i>Автозаполнение: {vehicle_license_plate}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_sts_vin)
async def process_sts_vin(message: Message, state: FSMContext) -> None:
    """Process STS VIN input."""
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

    await state.update_data(sts_vin=vin)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_license_plate)

    data = await state.get_data()
    vehicle_license_plate = data.get("vehicle_license_plate", "")

    await message.answer(
        f"🚙 <b>Госномер</b>\n\nВведите государственный номер:\n\nПример: А123БВ777\n\n<i>Автозаполнение: {vehicle_license_plate}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_sts_license_plate)
async def autofill_sts_license_plate(callback: CallbackQuery, state: FSMContext) -> None:
    """Autofill license plate field with vehicle data."""
    data = await state.get_data()
    vehicle_license_plate = data.get("vehicle_license_plate", "")
    await state.update_data(sts_license_plate=vehicle_license_plate)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_owner_name)

    await try_edit_text(
        callback,
        "👤 <b>ФИО владельца</b>\n\nВведите ФИО владельца:\n\nПример: Иванов Иван Иванович",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_sts_license_plate)
async def process_sts_license_plate(message: Message, state: FSMContext) -> None:
    """Process STS license plate input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите госномер.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    license_plate = message.text.strip().upper()
    await state.update_data(sts_license_plate=license_plate)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_owner_name)

    await message.answer(
        "👤 <b>ФИО владельца</b>\n\nВведите ФИО владельца:\n\nПример: Иванов Иван Иванович",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_sts_owner_name)
async def process_sts_owner_name(message: Message, state: FSMContext) -> None:
    """Process STS owner name input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите ФИО владельца.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    owner_name = message.text.strip()
    await state.update_data(sts_owner_name=owner_name)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_owner_address)

    await message.answer(
        "🏠 <b>Адрес владельца</b>\n\nВведите адрес владельца:\n\nПример: г. Москва, ул. Ленина, д. 1",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_sts_owner_address)
async def process_sts_owner_address(message: Message, state: FSMContext) -> None:
    """Process STS owner address input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите адрес владельца.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    owner_address = message.text.strip()
    await state.update_data(sts_owner_address=owner_address)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_engine_number)

    await message.answer(
        "🔧 <b>Номер двигателя</b>\n\nВведите номер двигателя (необязательно):\n\nПример: 2AZ-FE1234567",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_sts_engine_number)
async def skip_sts_engine_number(callback: CallbackQuery, state: FSMContext) -> None:
    """Skip engine number field."""
    await state.update_data(sts_engine_number=None)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_body_number)

    await try_edit_text(
        callback,
        "🚗 <b>Номер кузова</b>\n\nВведите номер кузова (необязательно):\n\nПример: JT2BF28K1234567890",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_sts_engine_number)
async def process_sts_engine_number(message: Message, state: FSMContext) -> None:
    """Process STS engine number input."""
    engine_number = message.text.strip() if message.text else None
    await state.update_data(sts_engine_number=engine_number)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_body_number)

    await message.answer(
        "🚗 <b>Номер кузова</b>\n\nВведите номер кузова (необязательно):\n\nПример: JT2BF28K1234567890",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_sts_body_number)
async def skip_sts_body_number(callback: CallbackQuery, state: FSMContext) -> None:
    """Skip body number field."""
    await state.update_data(sts_body_number=None)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_color)

    await try_edit_text(
        callback,
        "🎨 <b>Цвет автомобиля</b>\n\nВведите цвет автомобиля (необязательно):\n\nПример: Белый",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_sts_body_number)
async def process_sts_body_number(message: Message, state: FSMContext) -> None:
    """Process STS body number input."""
    body_number = message.text.strip() if message.text else None
    await state.update_data(sts_body_number=body_number)
    await state.set_state(VehicleDocumentStates.waiting_for_sts_color)

    await message.answer(
        "🎨 <b>Цвет автомобиля</b>\n\nВведите цвет автомобиля (необязательно):\n\nПример: Белый",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_sts_color)
async def skip_sts_color(callback: CallbackQuery, state: FSMContext) -> None:
    """Skip color field."""
    await state.update_data(sts_color=None)
    await state.set_state(VehicleDocumentStates.confirm_sts)

    data = await state.get_data()
    temp_sts = STS(
        series=data["sts_series"],
        number=data["sts_number"],
        issued_by=data["sts_issued_by"],
        issued_date=data["sts_issued_date"],
        registration_date=data["sts_registration_date"],
        vehicle_mark=data["sts_vehicle_mark"],
        vehicle_model=data["sts_vehicle_model"],
        year=data["sts_year"],
        vin=data["sts_vin"],
        license_plate=data["sts_license_plate"],
        owner_name=data["sts_owner_name"],
        owner_address=data["sts_owner_address"],
        engine_number=data.get("sts_engine_number"),
        body_number=data.get("sts_body_number"),
        color=data.get("sts_color"),
    )

    confirm_text = (
        "✅ <b>Подтверждение данных СТС</b>\n\n"
        f"<b>Серия:</b> {temp_sts.series}\n"
        f"<b>Номер:</b> {temp_sts.number}\n"
        f"<b>Кем выдан:</b> {temp_sts.issued_by}\n"
        f"<b>Дата выдачи:</b> {temp_sts.issued_date.strftime('%d.%m.%Y')}\n"
        f"<b>Дата регистрации:</b> {temp_sts.registration_date.strftime('%d.%m.%Y')}\n"
        f"<b>Марка:</b> {temp_sts.vehicle_mark}\n"
        f"<b>Модель:</b> {temp_sts.vehicle_model}\n"
        f"<b>Год:</b> {temp_sts.year}\n"
        f"<b>VIN:</b> {temp_sts.vin}\n"
        f"<b>Госномер:</b> {temp_sts.license_plate}\n"
        f"<b>Владелец:</b> {temp_sts.owner_name}\n"
        f"<b>Адрес владельца:</b> {temp_sts.owner_address}\n"
        f"<b>Двигатель:</b> {temp_sts.engine_number or 'Не указан'}\n"
        f"<b>Кузов:</b> {temp_sts.body_number or 'Не указан'}\n"
        f"<b>Цвет:</b> {temp_sts.color or 'Не указан'}\n\n"
        "Сохранить СТС?"
    )

    await try_edit_text(
        callback,
        confirm_text,
        reply_markup=get_yes_no_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_sts_color)
async def process_sts_color(message: Message, state: FSMContext) -> None:
    """Process STS color input."""
    color = message.text.strip() if message.text else None
    await state.update_data(sts_color=color)
    await state.set_state(VehicleDocumentStates.confirm_sts)

    data = await state.get_data()
    temp_sts = STS(
        series=data["sts_series"],
        number=data["sts_number"],
        issued_by=data["sts_issued_by"],
        issued_date=data["sts_issued_date"],
        registration_date=data["sts_registration_date"],
        vehicle_mark=data["sts_vehicle_mark"],
        vehicle_model=data["sts_vehicle_model"],
        year=data["sts_year"],
        vin=data["sts_vin"],
        license_plate=data["sts_license_plate"],
        owner_name=data["sts_owner_name"],
        owner_address=data["sts_owner_address"],
        engine_number=data.get("sts_engine_number"),
        body_number=data.get("sts_body_number"),
        color=data.get("sts_color"),
    )

    confirm_text = (
        "✅ <b>Подтверждение данных СТС</b>\n\n"
        f"<b>Серия:</b> {temp_sts.series}\n"
        f"<b>Номер:</b> {temp_sts.number}\n"
        f"<b>Кем выдан:</b> {temp_sts.issued_by}\n"
        f"<b>Дата выдачи:</b> {temp_sts.issued_date.strftime('%d.%m.%Y')}\n"
        f"<b>Дата регистрации:</b> {temp_sts.registration_date.strftime('%d.%m.%Y')}\n"
        f"<b>Марка:</b> {temp_sts.vehicle_mark}\n"
        f"<b>Модель:</b> {temp_sts.vehicle_model}\n"
        f"<b>Год:</b> {temp_sts.year}\n"
        f"<b>VIN:</b> {temp_sts.vin}\n"
        f"<b>Госномер:</b> {temp_sts.license_plate}\n"
        f"<b>Владелец:</b> {temp_sts.owner_name}\n"
        f"<b>Адрес владельца:</b> {temp_sts.owner_address}\n"
        f"<b>Двигатель:</b> {temp_sts.engine_number or 'Не указан'}\n"
        f"<b>Кузов:</b> {temp_sts.body_number or 'Не указан'}\n"
        f"<b>Цвет:</b> {temp_sts.color or 'Не указан'}\n\n"
        "Сохранить СТС?"
    )

    await message.answer(
        confirm_text,
        reply_markup=get_yes_no_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "yes", VehicleDocumentStates.confirm_sts)
async def confirm_sts_yes(callback: CallbackQuery, state: FSMContext) -> None:
    """Confirm STS creation."""
    data = await state.get_data()

    sts = STS(
        series=data["sts_series"],
        number=data["sts_number"],
        issued_by=data["sts_issued_by"],
        issued_date=data["sts_issued_date"],
        registration_date=data["sts_registration_date"],
        vehicle_mark=data["sts_vehicle_mark"],
        vehicle_model=data["sts_vehicle_model"],
        year=data["sts_year"],
        vin=data["sts_vin"],
        license_plate=data["sts_license_plate"],
        owner_name=data["sts_owner_name"],
        owner_address=data["sts_owner_address"],
        engine_number=data.get("sts_engine_number"),
        body_number=data.get("sts_body_number"),
        color=data.get("sts_color"),
    )

    vehicle_document = VehicleDocument(
        vehicle_id=data["vehicle_id"],
        document_type=VehicleDocumentType.STS,
        document_data=sts,
    )

    try:
        vehicle_document_service = await get_service_factory().get_vehicle_document_service()
        await vehicle_document_service.create_vehicle_document(vehicle_document)

        await state.clear()
        vehicle_service = await get_service_factory().get_vehicle_service()
        profile = await vehicle_service.get_vehicle_profile(data["vehicle_id"])
        if profile:
            from bot.handlers.vehicles import show_vehicle_profile

            await show_vehicle_profile(callback, profile)
        else:
            await try_edit_text(
                callback,
                "❌ <b>Ошибка</b>\n\nНе удалось загрузить профиль автомобиля.",
                reply_markup=get_back_to_vehicles_keyboard(),
                parse_mode="HTML",
            )
    except Exception as e:
        await try_edit_text(
            callback,
            f"❌ <b>Ошибка</b>\n\nНе удалось сохранить СТС: {str(e)}",
            reply_markup=get_back_to_vehicles_keyboard(),
            parse_mode="HTML",
        )

    await callback.answer()


@router.callback_query(F.data == "no", VehicleDocumentStates.confirm_sts)
async def confirm_sts_no(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel STS creation."""
    await state.clear()
    await try_edit_text(
        callback,
        "❌ <b>Создание СТС отменено</b>",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()
