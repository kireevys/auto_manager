"""Document management handlers."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.states import DriverLicenseStates, PassportStates
from bot.ui.clients import get_yes_no_keyboard
from bot.utils import parse_date, try_edit_text
from bot.views.clients import show_client_profile
from domain.models import ClientProfile, DriverLicense, Passport
from domain.services import get_service_factory

router = Router()


# === PASSPORT HANDLERS ===


@router.callback_query(F.data.startswith("add_passport_"))
async def callback_add_passport_for_client(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle add passport for specific client callback."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    client_id = int(callback.data.split("_")[-1])

    # Сохраняем ID клиента в состоянии
    await state.update_data(client_id=client_id)
    await state.set_state(PassportStates.waiting_for_series)

    await try_edit_text(
        callback,
        f"📄 <b>Добавление паспорта</b>\n\nКлиент ID: {client_id}\n\nВведите серию паспорта:\n\nПример: 1234",
    )
    await callback.answer()


@router.message(PassportStates.waiting_for_series)
async def process_passport_series(message: Message, state: FSMContext) -> None:
    """Process passport series input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    series = message.text.strip()
    if not series.isdigit() or len(series) != 4:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nСерия паспорта должна содержать 4 цифры.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(passport_series=series)
    await state.set_state(PassportStates.waiting_for_number)

    await message.answer(
        "📄 <b>Номер паспорта</b>\n\nВведите номер паспорта:\n\nПример: 567890",
        parse_mode="HTML",
    )


@router.message(PassportStates.waiting_for_number)
async def process_passport_number(message: Message, state: FSMContext) -> None:
    """Process passport number input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    number = message.text.strip()
    if not number.isdigit() or len(number) != 6:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНомер паспорта должен содержать 6 цифр.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(passport_number=number)
    await state.set_state(PassportStates.waiting_for_issued_by)

    await message.answer(
        "🏛️ <b>Кем выдан паспорт</b>\n\nВведите кем выдан паспорт:\n\nПример: ОВД Центрального района г. Москвы",
        parse_mode="HTML",
    )


@router.message(PassportStates.waiting_for_issued_by)
async def process_passport_issued_by(message: Message, state: FSMContext) -> None:
    """Process passport issued by input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    issued_by = message.text.strip()
    await state.update_data(passport_issued_by=issued_by)
    await state.set_state(PassportStates.waiting_for_issued_date)

    await message.answer(
        "📅 <b>Дата выдачи паспорта</b>\n\nВведите дату выдачи паспорта:\n\nПример: 15.03.2020",
        parse_mode="HTML",
    )


@router.message(PassportStates.waiting_for_issued_date)
async def process_passport_issued_date(message: Message, state: FSMContext) -> None:
    """Process passport issued date input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        issued_date = parse_date(message.text.strip())
        await state.update_data(passport_issued_date=issued_date)
        await state.set_state(PassportStates.waiting_for_birth_place)

        await message.answer(
            "🏠 <b>Место рождения</b>\n\nВведите место рождения (или отправьте /skip для пропуска):\n\nПример: г. Москва",
            parse_mode="HTML",
        )
    except ValueError:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНекорректный формат даты.\nИспользуйте формат ДД.ММ.ГГГГ:",
            parse_mode="HTML",
        )


@router.message(PassportStates.waiting_for_birth_place)
async def process_passport_birth_place(message: Message, state: FSMContext) -> None:
    """Process passport birth place input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    birth_place: str | None = message.text.strip()

    if birth_place == "/skip":
        birth_place = None

    await state.update_data(passport_birth_place=birth_place)
    await state.set_state(PassportStates.confirm_passport)

    # Показываем подтверждение паспорта
    data = await state.get_data()
    confirm_text = (
        "✅ <b>Подтверждение данных паспорта</b>\n\n"
        f"<b>Серия:</b> {data['passport_series']}\n"
        f"<b>Номер:</b> {data['passport_number']}\n"
        f"<b>Кем выдан:</b> {data['passport_issued_by']}\n"
        f"<b>Дата выдачи:</b> {data['passport_issued_date']}\n"
        f"<b>Место рождения:</b> {data.get('passport_birth_place', 'Не указано')}\n\n"
        "Сохранить паспорт?"
    )

    await message.answer(
        confirm_text,
        reply_markup=get_yes_no_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "yes", PassportStates.confirm_passport)
async def confirm_passport_yes(callback: CallbackQuery, state: FSMContext) -> None:
    """Confirm passport creation."""
    data = await state.get_data()

    # Создаем паспорт
    passport = Passport(
        series=data["passport_series"],
        number=data["passport_number"],
        issued_by=data["passport_issued_by"],
        issued_date=data["passport_issued_date"],
        birth_place=data.get("passport_birth_place"),
    )

    client_id = data.get("client_id")
    if not client_id:
        await try_edit_text(
            callback,
            "❌ <b>Ошибка</b>\n\nНе удалось определить ID клиента.",
        )
        await callback.answer()
        return

    # Сохраняем в базу данных
    document_service = await get_service_factory().get_document_service()
    document_id = await document_service.create_passport(client_id, passport)

    await state.clear()

    # Возвращаемся к профилю клиента
    await try_edit_text(
        callback,
        f"✅ <b>Паспорт успешно добавлен!</b>\n\n"
        f"<b>Серия:</b> {passport.series}\n"
        f"<b>Номер:</b> {passport.number}\n"
        f"<b>ID документа:</b> {document_id}\n\n",
    )

    # Перенаправляем к профилю клиента
    if profile := await _client_profile(client_id):
        await show_client_profile(callback, profile)
    await callback.answer()


@router.callback_query(F.data == "no", PassportStates.confirm_passport)
async def confirm_passport_no(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel passport creation."""
    await state.clear()
    await try_edit_text(
        callback,
        "❌ <b>Создание паспорта отменено</b>\n\nВыберите действие:",
    )
    await callback.answer()


# === DRIVER LICENSE HANDLERS ===


@router.callback_query(F.data.startswith("add_license_"))
async def callback_add_license_for_client(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle add driver license for specific client callback."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    client_id = int(callback.data.split("_")[-1])

    # Сохраняем ID клиента в состоянии
    await state.update_data(client_id=client_id)
    await state.set_state(DriverLicenseStates.waiting_for_series)

    await try_edit_text(
        callback,
        f"🚗 <b>Добавление водительских прав</b>\n\nКлиент ID: {client_id}\n\nВведите серию водительских прав:\n\nПример: 1234",
    )
    await callback.answer()


@router.message(DriverLicenseStates.waiting_for_series)
async def process_license_series(message: Message, state: FSMContext) -> None:
    """Process license series input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    series = message.text.strip()
    if not series.isdigit() or len(series) != 4:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nСерия водительских прав должна содержать 4 цифры.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(license_series=series)
    await state.set_state(DriverLicenseStates.waiting_for_number)

    await message.answer(
        "🚗 <b>Номер водительских прав</b>\n\nВведите номер водительских прав:\n\nПример: 567890",
        parse_mode="HTML",
    )


@router.message(DriverLicenseStates.waiting_for_number)
async def process_license_number(message: Message, state: FSMContext) -> None:
    """Process license number input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    number = message.text.strip()
    if not number.isdigit() or len(number) != 6:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНомер водительских прав должен содержать 6 цифр.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(license_number=number)
    await state.set_state(DriverLicenseStates.waiting_for_issued_by)

    await message.answer(
        "🏛️ <b>Кем выданы права</b>\n\nВведите кем выданы водительские права:\n\nПример: ГИБДД г. Москвы",
        parse_mode="HTML",
    )


@router.message(DriverLicenseStates.waiting_for_issued_by)
async def process_license_issued_by(message: Message, state: FSMContext) -> None:
    """Process license issued by input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    issued_by = message.text.strip()
    await state.update_data(license_issued_by=issued_by)
    await state.set_state(DriverLicenseStates.waiting_for_issued_date)

    await message.answer(
        "📅 <b>Дата выдачи прав</b>\n\nВведите дату выдачи водительских прав:\n\nПример: 15.03.2020",
        parse_mode="HTML",
    )


@router.message(DriverLicenseStates.waiting_for_issued_date)
async def process_license_issued_date(message: Message, state: FSMContext) -> None:
    """Process license issued date input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        issued_date = parse_date(message.text.strip())
        await state.update_data(license_issued_date=issued_date)
        await state.set_state(DriverLicenseStates.waiting_for_expires_date)

        await message.answer(
            "📅 <b>Дата окончания срока действия</b>\n\nВведите дату окончания срока действия прав:\n\nПример: 15.03.2030",
            parse_mode="HTML",
        )
    except ValueError:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНекорректный формат даты.\nИспользуйте формат ДД.ММ.ГГГГ:",
            parse_mode="HTML",
        )


@router.message(DriverLicenseStates.waiting_for_expires_date)
async def process_license_expires_date(message: Message, state: FSMContext) -> None:
    """Process license expires date input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        expires_date = parse_date(message.text.strip())
        await state.update_data(license_expires_date=expires_date)
        await state.set_state(DriverLicenseStates.waiting_for_categories)

        await message.answer(
            "🚗 <b>Категории водительских прав</b>\n\nВведите категории (или отправьте /skip для пропуска):\n\nПример: B, C",
            parse_mode="HTML",
        )
    except ValueError:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nНекорректный формат даты.\nИспользуйте формат ДД.ММ.ГГГГ:",
            parse_mode="HTML",
        )


@router.message(DriverLicenseStates.waiting_for_categories)
async def process_license_categories(message: Message, state: FSMContext) -> None:
    """Process license categories input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите текст.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    categories: str | None = message.text.strip()

    if categories == "/skip":
        categories = None

    await state.update_data(license_categories=categories)
    await state.set_state(DriverLicenseStates.confirm_license)

    # Показываем подтверждение водительских прав
    data = await state.get_data()
    confirm_text = (
        "✅ <b>Подтверждение данных водительских прав</b>\n\n"
        f"<b>Серия:</b> {data['license_series']}\n"
        f"<b>Номер:</b> {data['license_number']}\n"
        f"<b>Кем выданы:</b> {data['license_issued_by']}\n"
        f"<b>Дата выдачи:</b> {data['license_issued_date']}\n"
        f"<b>Дата окончания:</b> {data['license_expires_date']}\n"
        f"<b>Категории:</b> {data.get('license_categories', 'Не указаны')}\n\n"
        "Сохранить водительские права?"
    )

    await message.answer(
        confirm_text,
        reply_markup=get_yes_no_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "yes", DriverLicenseStates.confirm_license)
async def confirm_license_yes(callback: CallbackQuery, state: FSMContext) -> None:
    """Confirm driver license creation."""
    data = await state.get_data()

    # Создаем водительские права
    license_doc = DriverLicense(
        series=data["license_series"],
        number=data["license_number"],
        issued_by=data["license_issued_by"],
        issued_date=data["license_issued_date"],
        expires_date=data["license_expires_date"],
        categories=data.get("license_categories"),
    )

    client_id = data.get("client_id")
    if not client_id:
        await try_edit_text(
            callback,
            "❌ <b>Ошибка</b>\n\nНе удалось определить ID клиента.",
        )
        await callback.answer()
        return

    # Сохраняем в базу данных
    document_service = await get_service_factory().get_document_service()
    document_id = await document_service.create_driver_license(client_id, license_doc)

    await state.clear()

    await try_edit_text(
        callback,
        f"✅ <b>Водительские права успешно добавлены!</b>\n\n"
        f"<b>Серия:</b> {license_doc.series}\n"
        f"<b>Номер:</b> {license_doc.number}\n"
        f"<b>ID документа:</b> {document_id}\n\n",
    )

    # Перенаправляем к профилю клиента
    if profile := await _client_profile(client_id):
        await show_client_profile(callback, profile)
    await callback.answer()


@router.callback_query(F.data == "no", DriverLicenseStates.confirm_license)
async def confirm_license_no(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel driver license creation."""
    await state.clear()
    await try_edit_text(
        callback,
        "❌ <b>Создание водительских прав отменено</b>\n\nВыберите действие:",
    )
    await callback.answer()


async def _client_profile(client_id: int) -> ClientProfile | None:
    """Get client profile by ID."""
    client_service = await get_service_factory().get_client_service()
    return await client_service.get_client_profile(client_id)
