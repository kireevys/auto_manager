"""PTS (Паспорт транспортного средства) document handlers."""

import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.states import VehicleDocumentStates
from bot.ui.vehicles import get_back_to_vehicles_keyboard, get_skip_or_back_keyboard, get_yes_no_keyboard
from bot.utils import parse_date, try_edit_text
from domain.models import PTS, VehicleDocument, VehicleDocumentType
from domain.services import get_service_factory

router = Router()


@router.callback_query(F.data.startswith("add_pts_"))
async def callback_add_pts(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle add PTS callback."""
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
    )
    await state.set_state(VehicleDocumentStates.waiting_for_pts_series)

    await try_edit_text(
        callback,
        "📋 <b>Добавление ПТС</b>\n\nВведите <b>серию</b> ПТС (2 цифры + 2 буквы):\n\nПример: 77AA или 77 AA",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_pts_series)
async def process_pts_series(message: Message, state: FSMContext) -> None:
    """Process PTS series input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите серию ПТС.\nПопробуйте еще раз:",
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
            "❌ <b>Ошибка</b>\n\nСерия ПТС должна быть в формате: 2 цифры + 2 буквы или 2 цифры + пробел + 2 буквы.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(pts_series=series)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_number)

    await message.answer(
        "📋 <b>Добавление ПТС</b>\n\nВведите <b>номер</b> ПТС (6 цифр):\n\nПример: 123456",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_pts_number)
async def process_pts_number(message: Message, state: FSMContext) -> None:
    """Process PTS number input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите номер ПТС.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    number = message.text.strip()
    if len(number) != 6 or not number.isdigit():
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНомер ПТС должен содержать 6 цифр.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(pts_number=number)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_issued_by)

    await message.answer(
        "🏛️ <b>Кем выдан</b>\n\nВведите кем выдан ПТС:\n\nПример: ГИБДД г. Москвы",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_pts_issued_by)
async def process_pts_issued_by(message: Message, state: FSMContext) -> None:
    """Process PTS issued by input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите кем выдан ПТС.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    issued_by = message.text.strip()
    await state.update_data(pts_issued_by=issued_by)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_issued_date)

    await message.answer(
        "📅 <b>Дата выдачи</b>\n\nВведите дату выдачи ПТС:\n\nПример: 15.03.2020",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_pts_issued_date)
async def process_pts_issued_date(message: Message, state: FSMContext) -> None:
    """Process PTS issued date input."""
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

    await state.update_data(pts_issued_date=issued_date)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_vehicle_mark)

    # Получаем данные автомобиля из состояния
    data = await state.get_data()
    vehicle_brand = data.get("vehicle_brand", "")

    await message.answer(
        f"🚗 <b>Марка автомобиля</b>\n\nВведите марку автомобиля:\n\nПример: Toyota\n\n<i>Автозаполнение: {vehicle_brand}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_pts_vehicle_mark)
async def autofill_pts_vehicle_mark(callback: CallbackQuery, state: FSMContext) -> None:
    """Autofill vehicle mark field with vehicle data."""
    data = await state.get_data()
    vehicle_brand = data.get("vehicle_brand", "")
    await state.update_data(pts_vehicle_mark=vehicle_brand)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_vehicle_model)

    vehicle_model = data.get("vehicle_model", "")
    await try_edit_text(
        callback,
        f"🚙 <b>Модель автомобиля</b>\n\nВведите модель автомобиля:\n\nПример: Camry\n\n<i>Автозаполнение: {vehicle_model}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_pts_vehicle_mark)
async def process_pts_vehicle_mark(message: Message, state: FSMContext) -> None:
    """Process PTS vehicle mark input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите марку автомобиля.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    vehicle_mark = message.text.strip()
    await state.update_data(pts_vehicle_mark=vehicle_mark)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_vehicle_model)

    # Получаем данные автомобиля из состояния
    data = await state.get_data()
    vehicle_model = data.get("vehicle_model", "")

    await message.answer(
        f"🚙 <b>Модель автомобиля</b>\n\nВведите модель автомобиля:\n\nПример: Camry\n\n<i>Автозаполнение: {vehicle_model}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_pts_vehicle_model)
async def autofill_pts_vehicle_model(callback: CallbackQuery, state: FSMContext) -> None:
    """Autofill vehicle model field with vehicle data."""
    data = await state.get_data()
    vehicle_model = data.get("vehicle_model", "")
    await state.update_data(pts_vehicle_model=vehicle_model)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_year)

    vehicle_year = data.get("vehicle_year", "")
    await try_edit_text(
        callback,
        f"📅 <b>Год выпуска</b>\n\nВведите год выпуска автомобиля:\n\nПример: 2020\n\n<i>Автозаполнение: {vehicle_year}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_pts_vehicle_model)
async def process_pts_vehicle_model(message: Message, state: FSMContext) -> None:
    """Process PTS vehicle model input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите модель автомобиля.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    vehicle_model = message.text.strip()
    await state.update_data(pts_vehicle_model=vehicle_model)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_year)

    # Получаем данные автомобиля из состояния
    data = await state.get_data()
    vehicle_year = data.get("vehicle_year", "")

    await message.answer(
        f"📅 <b>Год выпуска</b>\n\nВведите год выпуска автомобиля:\n\nПример: 2020\n\n<i>Автозаполнение: {vehicle_year}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_pts_year)
async def autofill_pts_year(callback: CallbackQuery, state: FSMContext) -> None:
    """Autofill year field with vehicle data."""
    data = await state.get_data()
    vehicle_year = data.get("vehicle_year", "")
    await state.update_data(pts_year=vehicle_year)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_vin)

    vehicle_vin = data.get("vehicle_vin", "")
    await try_edit_text(
        callback,
        f"🔢 <b>VIN номер</b>\n\nВведите VIN номер автомобиля:\n\nПример: 1HGBH41JXMN109186\n\n<i>Автозаполнение: {vehicle_vin}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_pts_year)
async def process_pts_year(message: Message, state: FSMContext) -> None:
    """Process PTS year input."""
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

    await state.update_data(pts_year=year)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_vin)

    # Получаем данные автомобиля из состояния
    data = await state.get_data()
    vehicle_vin = data.get("vehicle_vin", "")

    await message.answer(
        f"🔢 <b>VIN номер</b>\n\nВведите VIN номер автомобиля:\n\nПример: 1HGBH41JXMN109186\n\n<i>Автозаполнение: {vehicle_vin}</i>",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_pts_vin)
async def autofill_pts_vin(callback: CallbackQuery, state: FSMContext) -> None:
    """Autofill VIN field with vehicle data."""
    data = await state.get_data()
    vehicle_vin = data.get("vehicle_vin", "")
    await state.update_data(pts_vin=vehicle_vin)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_engine_number)

    await try_edit_text(
        callback,
        "🔧 <b>Номер двигателя</b>\n\nВведите номер двигателя (необязательно):\n\nПример: 2AZ-FE1234567",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_pts_vin)
async def process_pts_vin(message: Message, state: FSMContext) -> None:
    """Process PTS VIN input."""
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

    await state.update_data(pts_vin=vin)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_engine_number)

    await message.answer(
        "🔧 <b>Номер двигателя</b>\n\nВведите номер двигателя (необязательно):\n\nПример: 2AZ-FE1234567",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_pts_engine_number)
async def skip_pts_engine_number(callback: CallbackQuery, state: FSMContext) -> None:
    """Skip engine number field."""
    await state.update_data(pts_engine_number=None)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_body_number)

    await try_edit_text(
        callback,
        "🚗 <b>Номер кузова</b>\n\nВведите номер кузова (необязательно):\n\nПример: JT2BF28K1234567890",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_pts_engine_number)
async def process_pts_engine_number(message: Message, state: FSMContext) -> None:
    """Process PTS engine number input."""
    engine_number = message.text.strip() if message.text else None
    await state.update_data(pts_engine_number=engine_number)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_body_number)

    await message.answer(
        "🚗 <b>Номер кузова</b>\n\nВведите номер кузова (необязательно):\n\nПример: JT2BF28K1234567890",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_pts_body_number)
async def skip_pts_body_number(callback: CallbackQuery, state: FSMContext) -> None:
    """Skip body number field."""
    await state.update_data(pts_body_number=None)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_color)

    await try_edit_text(
        callback,
        "🎨 <b>Цвет автомобиля</b>\n\nВведите цвет автомобиля (необязательно):\n\nПример: Белый",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_pts_body_number)
async def process_pts_body_number(message: Message, state: FSMContext) -> None:
    """Process PTS body number input."""
    body_number = message.text.strip() if message.text else None
    await state.update_data(pts_body_number=body_number)
    await state.set_state(VehicleDocumentStates.waiting_for_pts_color)

    await message.answer(
        "🎨 <b>Цвет автомобиля</b>\n\nВведите цвет автомобиля (необязательно):\n\nПример: Белый",
        reply_markup=get_skip_or_back_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "autofill_field", VehicleDocumentStates.waiting_for_pts_color)
async def skip_pts_color(callback: CallbackQuery, state: FSMContext) -> None:
    """Skip color field."""
    await state.update_data(pts_color=None)
    await state.set_state(VehicleDocumentStates.confirm_pts)

    data = await state.get_data()
    temp_pts = PTS(
        series=data["pts_series"],
        number=data["pts_number"],
        issued_by=data["pts_issued_by"],
        issued_date=data["pts_issued_date"],
        vehicle_mark=data["pts_vehicle_mark"],
        vehicle_model=data["pts_vehicle_model"],
        year=data["pts_year"],
        vin=data["pts_vin"],
        engine_number=data.get("pts_engine_number"),
        body_number=data.get("pts_body_number"),
        color=data.get("pts_color"),
    )

    confirm_text = (
        "✅ <b>Подтверждение данных ПТС</b>\n\n"
        f"<b>Серия:</b> {temp_pts.series}\n"
        f"<b>Номер:</b> {temp_pts.number}\n"
        f"<b>Кем выдан:</b> {temp_pts.issued_by}\n"
        f"<b>Дата выдачи:</b> {temp_pts.issued_date.strftime('%d.%m.%Y')}\n"
        f"<b>Марка:</b> {temp_pts.vehicle_mark}\n"
        f"<b>Модель:</b> {temp_pts.vehicle_model}\n"
        f"<b>Год:</b> {temp_pts.year}\n"
        f"<b>VIN:</b> {temp_pts.vin}\n"
        f"<b>Двигатель:</b> {temp_pts.engine_number or 'Не указан'}\n"
        f"<b>Кузов:</b> {temp_pts.body_number or 'Не указан'}\n"
        f"<b>Цвет:</b> {temp_pts.color or 'Не указан'}\n\n"
        "Сохранить ПТС?"
    )

    await try_edit_text(
        callback,
        confirm_text,
        reply_markup=get_yes_no_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_pts_color)
async def process_pts_color(message: Message, state: FSMContext) -> None:
    """Process PTS color input."""
    color = message.text.strip() if message.text else None
    await state.update_data(pts_color=color)
    await state.set_state(VehicleDocumentStates.confirm_pts)

    data = await state.get_data()
    temp_pts = PTS(
        series=data["pts_series"],
        number=data["pts_number"],
        issued_by=data["pts_issued_by"],
        issued_date=data["pts_issued_date"],
        vehicle_mark=data["pts_vehicle_mark"],
        vehicle_model=data["pts_vehicle_model"],
        year=data["pts_year"],
        vin=data["pts_vin"],
        engine_number=data.get("pts_engine_number"),
        body_number=data.get("pts_body_number"),
        color=data.get("pts_color"),
    )

    confirm_text = (
        "✅ <b>Подтверждение данных ПТС</b>\n\n"
        f"<b>Серия:</b> {temp_pts.series}\n"
        f"<b>Номер:</b> {temp_pts.number}\n"
        f"<b>Кем выдан:</b> {temp_pts.issued_by}\n"
        f"<b>Дата выдачи:</b> {temp_pts.issued_date.strftime('%d.%m.%Y')}\n"
        f"<b>Марка:</b> {temp_pts.vehicle_mark}\n"
        f"<b>Модель:</b> {temp_pts.vehicle_model}\n"
        f"<b>Год:</b> {temp_pts.year}\n"
        f"<b>VIN:</b> {temp_pts.vin}\n"
        f"<b>Двигатель:</b> {temp_pts.engine_number or 'Не указан'}\n"
        f"<b>Кузов:</b> {temp_pts.body_number or 'Не указан'}\n"
        f"<b>Цвет:</b> {temp_pts.color or 'Не указан'}\n\n"
        "Сохранить ПТС?"
    )

    await message.answer(
        confirm_text,
        reply_markup=get_yes_no_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "yes", VehicleDocumentStates.confirm_pts)
async def confirm_pts_yes(callback: CallbackQuery, state: FSMContext) -> None:
    """Confirm PTS creation."""
    data = await state.get_data()

    pts = PTS(
        series=data["pts_series"],
        number=data["pts_number"],
        issued_by=data["pts_issued_by"],
        issued_date=data["pts_issued_date"],
        vehicle_mark=data["pts_vehicle_mark"],
        vehicle_model=data["pts_vehicle_model"],
        year=data["pts_year"],
        vin=data["pts_vin"],
        engine_number=data.get("pts_engine_number"),
        body_number=data.get("pts_body_number"),
        color=data.get("pts_color"),
    )

    vehicle_document = VehicleDocument(
        vehicle_id=data["vehicle_id"],
        document_type=VehicleDocumentType.PTS,
        document_data=pts,
    )

    try:
        vehicle_document_service = await get_service_factory().get_vehicle_document_service()
        await vehicle_document_service.create_vehicle_document(vehicle_document)

        await state.clear()
        vehicle_service = await get_service_factory().get_vehicle_service()
        profile = await vehicle_service.get_vehicle_profile(data["vehicle_id"])
        if profile:
            await try_edit_text(
                callback,
                "✅ <b>ПТС успешно добавлен!</b>",
                reply_markup=get_back_to_vehicles_keyboard(),
                parse_mode="HTML",
            )
            from bot.handlers.vehicles import show_vehicle_profile

            await show_vehicle_profile(callback, profile)
        else:
            await try_edit_text(
                callback,
                "❌ <b>Ошибка</b>\n\nНе удалось загрузить профиль автомобиля.",
                reply_markup=get_back_to_vehicles_keyboard(),
                parse_mode="HTML",
            )
    except ValueError as e:
        await try_edit_text(
            callback,
            f"❌ <b>Ошибка</b>\n\n{e}",
            reply_markup=get_yes_no_keyboard(),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data == "no", VehicleDocumentStates.confirm_pts)
async def confirm_pts_no(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel PTS creation."""
    await state.clear()
    await try_edit_text(
        callback,
        "❌ <b>Создание ПТС отменено</b>",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()
