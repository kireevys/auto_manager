"""Contract handlers."""

import datetime
from decimal import Decimal

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.states import ContractStates
from bot.ui.contracts import (
    get_contract_client_selection_keyboard,
    get_contract_confirmation_keyboard,
    get_contract_vehicle_selection_keyboard,
)
from bot.utils import try_edit_text
from domain.models import Contract, VehicleStatus
from domain.services import get_service_factory

router = Router()


@router.callback_query(F.data == "contract_select_from_list")
async def callback_contract_select_from_list(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle select client from list for contract."""
    # Получаем список клиентов через сервис
    client_service = await get_service_factory().get_client_service()
    clients = await client_service.get_all_clients()

    if not clients:
        await try_edit_text(
            callback,
            "❌ <b>Нет клиентов</b>\n\nСначала добавьте клиентов для заключения договора.",
            parse_mode="HTML",
        )
        await callback.answer()
        return

    await try_edit_text(
        callback,
        "👤 <b>Выбор клиента для договора</b>\n\nВыберите клиента из списка:",
        reply_markup=get_contract_client_selection_keyboard(clients),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "contract_search_client")
async def callback_contract_search_client(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle search client for contract."""
    await state.set_state(ContractStates.waiting_for_client_search)

    await try_edit_text(
        callback,
        "🔍 <b>Поиск клиента</b>\n\nВведите фамилию или номер телефона клиента:",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(ContractStates.waiting_for_client_search)
async def process_client_search_for_contract(message: Message, state: FSMContext) -> None:
    """Process client search for contract."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите фамилию или номер телефона клиента.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    search_query = message.text.strip()

    # Ищем клиентов через сервис
    client_service = await get_service_factory().get_client_service()
    clients = await client_service.search_clients(search_query)

    if not clients:
        await message.answer(
            f"❌ <b>Клиент не найден</b>\n\nПо запросу '{search_query}' клиенты не найдены.\nПопробуйте другой поиск:",
            parse_mode="HTML",
        )
        return

    if len(clients) == 1:
        # Если найден один клиент, сразу выбираем его
        await state.update_data(client_id=clients[0].id)
        await state.set_state(ContractStates.waiting_for_vehicle_selection)

        # Получаем список автомобилей и фильтруем только в гараже
        vehicle_service = await get_service_factory().get_vehicle_service()
        vehicles = await vehicle_service.get_all_vehicles()
        garage_vehicles = [v for v in vehicles if v.status == VehicleStatus.GARAGE]

        if not garage_vehicles:
            await message.answer(
                "❌ <b>Нет доступных автомобилей</b>\n\nВсе автомобили заняты. Сначала добавьте автомобили в гараж.",
                parse_mode="HTML",
            )
            return

        await message.answer(
            f"✅ <b>Клиент найден:</b> {clients[0].get_full_name()}\n\n🚗 <b>Выберите автомобиль</b>\n\nВыберите автомобиль для заключения договора:",
            reply_markup=get_contract_vehicle_selection_keyboard(garage_vehicles),
            parse_mode="HTML",
        )
    elif len(clients) <= 10:
        # Если найдено до 10 клиентов, показываем список для выбора
        await message.answer(
            f"🔍 <b>Найдено клиентов:</b> {len(clients)}\n\nВыберите нужного клиента:",
            reply_markup=get_contract_client_selection_keyboard(clients),
            parse_mode="HTML",
        )
    else:
        # Если найдено слишком много клиентов, просим уточнить поиск
        await message.answer(
            f"🔍 <b>Найдено слишком много клиентов:</b> {len(clients)}\n\nПожалуйста, уточните поиск. Введите более конкретную фамилию или номер телефона:",
            parse_mode="HTML",
        )


@router.message(ContractStates.waiting_for_vehicle_search)
async def process_vehicle_search_for_contract(message: Message, state: FSMContext) -> None:
    """Process vehicle search for contract."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите госномер автомобиля.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    license_plate = message.text.strip().upper()

    # Ищем автомобиль по госномеру через сервис
    vehicle_service = await get_service_factory().get_vehicle_service()
    vehicles = await vehicle_service.search_vehicles(license_plate)

    # Фильтруем только по точному совпадению госномера и статусу "garage"
    exact_match = [v for v in vehicles if v.status == VehicleStatus.GARAGE]

    if not exact_match:
        await message.answer(
            f"❌ <b>Автомобиль не найден</b>\n\nПо госномеру '{license_plate}' не найдено автомобилей в гараже.\nВозможно, автомобиль уже в аренде или продан.\nПопробуйте другой поиск:",
            parse_mode="HTML",
        )
        return

    if len(exact_match) == 1:
        # Если найден один автомобиль, сразу выбираем его
        await state.update_data(vehicle_id=exact_match[0].id)
        await state.set_state(ContractStates.waiting_for_monthly_payment)

        await message.answer(
            f"✅ <b>Автомобиль найден:</b> {exact_match[0].brand} {exact_match[0].model} ({exact_match[0].license_plate})\n\n💰 <b>Введите ежемесячную сумму</b>\n\nВведите ежемесячную сумму платежа (в рублях):",
            parse_mode="HTML",
        )
    else:
        # Если найдено несколько автомобилей (маловероятно, но на всякий случай)
        await message.answer(
            f"🔍 <b>Найдено автомобилей:</b> {len(exact_match)}\n\nВыберите нужный автомобиль:",
            reply_markup=get_contract_vehicle_selection_keyboard(exact_match),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith("contract_select_client_"))
async def callback_contract_select_client(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle client selection for contract."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    client_id = int(callback.data.split("_")[-1])
    await state.update_data(client_id=client_id)
    await state.set_state(ContractStates.waiting_for_vehicle_selection)

    # Получаем список автомобилей и фильтруем только в гараже
    vehicle_service = await get_service_factory().get_vehicle_service()
    vehicles = await vehicle_service.get_all_vehicles()
    garage_vehicles = [v for v in vehicles if v.status == VehicleStatus.GARAGE]

    if not garage_vehicles:
        await try_edit_text(
            callback,
            "❌ <b>Нет доступных автомобилей</b>\n\nВсе автомобили заняты. Сначала добавьте автомобили в гараж.",
            parse_mode="HTML",
        )
        await callback.answer()
        return

    await try_edit_text(
        callback,
        "🚗 <b>Выберите автомобиль</b>\n\nВыберите автомобиль для заключения договора:",
        reply_markup=get_contract_vehicle_selection_keyboard(garage_vehicles),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("contract_select_vehicle_"))
async def callback_select_vehicle_for_contract(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle vehicle selection for contract."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    vehicle_id = int(callback.data.split("_")[-1])
    await state.update_data(vehicle_id=vehicle_id)
    await state.set_state(ContractStates.waiting_for_monthly_payment)

    await try_edit_text(
        callback,
        "💰 <b>Введите ежемесячную сумму</b>\n\nВведите ежемесячную сумму платежа (в рублях):",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(ContractStates.waiting_for_monthly_payment)
async def process_monthly_payment(message: Message, state: FSMContext) -> None:
    """Process monthly payment input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите ежемесячную сумму.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        monthly_payment = Decimal(message.text.strip().replace(",", "."))
        if monthly_payment <= 0:
            raise ValueError("Amount must be positive")
    except (ValueError, TypeError):
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите корректную сумму (например: 50000).\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(monthly_payment=monthly_payment)
    await state.set_state(ContractStates.waiting_for_payment_day)

    await message.answer(
        "📅 <b>Введите день ежемесячной оплаты</b>\n\nВведите число месяца для ежемесячной оплаты (1-31):",
        parse_mode="HTML",
    )


@router.message(ContractStates.waiting_for_payment_day)
async def process_payment_day(message: Message, state: FSMContext) -> None:
    """Process payment day input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите день месяца.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        payment_day = int(message.text.strip())
        if not 1 <= payment_day <= 31:
            raise ValueError("Day must be between 1 and 31")
    except (ValueError, TypeError):
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите корректный день месяца (1-31).\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(payment_day=payment_day)
    await state.set_state(ContractStates.waiting_for_buyout_amount)

    await message.answer(
        "💎 <b>Введите сумму выкупа</b>\n\nВведите сумму выкупа автомобиля (в рублях):",
        parse_mode="HTML",
    )


@router.message(ContractStates.waiting_for_buyout_amount)
async def process_buyout_amount(message: Message, state: FSMContext) -> None:
    """Process buyout amount input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите сумму выкупа.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    try:
        buyout_amount = Decimal(message.text.strip().replace(",", "."))
        if buyout_amount <= 0:
            raise ValueError("Amount must be positive")
    except (ValueError, TypeError):
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите корректную сумму (например: 500000).\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(buyout_amount=buyout_amount)
    await state.set_state(ContractStates.confirm_contract)

    # Получаем данные для подтверждения через сервисы
    data = await state.get_data()

    if "client_id" not in data:
        await state.set_state(ContractStates.waiting_for_client_search)
        await message.answer(
            "👤 <b>Выберите клиента</b>\n\nВведите фамилию или номер телефона клиента:",
            parse_mode="HTML",
        )
        return

    if "vehicle_id" not in data:
        await state.set_state(ContractStates.waiting_for_vehicle_search)
        await message.answer(
            "🚗 <b>Выберите автомобиль</b>\n\nВведите госномер автомобиля (например: А123БВ77):",
            parse_mode="HTML",
        )
        return

    client_service = await get_service_factory().get_client_service()
    vehicle_service = await get_service_factory().get_vehicle_service()

    client = await client_service.get_client_by_id(data["client_id"])
    vehicle = await vehicle_service.get_vehicle_by_id(data["vehicle_id"])

    if not client or not vehicle:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nКлиент или автомобиль не найден. Попробуйте еще раз.",
            parse_mode="HTML",
        )
        return

    # Генерируем номер договора
    contract_number = f"d{datetime.date.today().strftime('%Y%m%d')}{hash(str(data)) % 100000:05d}"

    confirmation_text = (
        f"📋 <b>Подтверждение договора</b>\n\n"
        f"<b>Номер договора:</b> {contract_number}\n"
        f"<b>Клиент:</b> {client.get_full_name()}\n"
        f"<b>Автомобиль:</b> {vehicle.brand} {vehicle.model} ({vehicle.license_plate})\n"
        f"<b>Ежемесячный платеж:</b> {data['monthly_payment']:,.0f} ₽\n"
        f"<b>День оплаты:</b> {data['payment_day']}\n"
        f"<b>Сумма выкупа:</b> {data['buyout_amount']:,.0f} ₽\n\n"
        f"Подтвердить создание договора?"
    )

    await message.answer(
        confirmation_text,
        reply_markup=get_contract_confirmation_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "contract_confirm_yes")
async def callback_confirm_yes(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle contract confirmation."""
    data = await state.get_data()

    if "client_id" not in data or "vehicle_id" not in data:
        await try_edit_text(
            callback,
            "❌ <b>Ошибка</b>\n\nНе все данные заполнены. Попробуйте еще раз.",
            parse_mode="HTML",
        )
        await callback.answer()
        return

    # Генерируем номер договора
    contract_number = f"d{datetime.date.today().strftime('%Y%m%d')}{hash(str(data)) % 100000:05d}"

    # Создаем договор через сервис
    contract_service = await get_service_factory().get_contract_service()

    contract = Contract(
        contract_number=contract_number,
        client_id=data["client_id"],
        vehicle_id=data["vehicle_id"],
        monthly_payment=data["monthly_payment"],
        payment_day=data["payment_day"],
        buyout_amount=data["buyout_amount"],
        created_at=datetime.datetime.now(),
    )

    await contract_service.create_contract(contract)

    # Обновляем статус автомобиля на "в аренде"
    vehicle_service = await get_service_factory().get_vehicle_service()
    await vehicle_service.update_vehicle_status(data["vehicle_id"], VehicleStatus.RENTED)

    # Получаем данные для отображения
    client_service = await get_service_factory().get_client_service()
    vehicle_service = await get_service_factory().get_vehicle_service()

    client = await client_service.get_client_by_id(data["client_id"])
    vehicle = await vehicle_service.get_vehicle_by_id(data["vehicle_id"])

    if not client or not vehicle:
        await try_edit_text(
            callback,
            "❌ <b>Ошибка</b>\n\nКлиент или автомобиль не найден.",
            parse_mode="HTML",
        )
        await callback.answer()
        return

    await try_edit_text(
        callback,
        f"✅ <b>Договор создан успешно!</b>\n\n"
        f"<b>Номер договора:</b> {contract_number}\n"
        f"<b>Клиент:</b> {client.get_full_name()}\n"
        f"<b>Автомобиль:</b> {vehicle.brand} {vehicle.model} ({vehicle.license_plate})\n"
        f"<b>Ежемесячный платеж:</b> {data['monthly_payment']:,.0f} ₽\n"
        f"<b>День оплаты:</b> {data['payment_day']}\n"
        f"<b>Сумма выкупа:</b> {data['buyout_amount']:,.0f} ₽\n\n"
        f"Автомобиль переведен в статус 'В аренде'.",
        parse_mode="HTML",
    )
    await callback.answer()

    await state.clear()


@router.callback_query(F.data == "contract_confirm_no")
async def callback_confirm_no(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle contract cancellation."""
    await try_edit_text(
        callback,
        "❌ <b>Создание договора отменено</b>\n\nДоговор не был создан.",
        parse_mode="HTML",
    )
    await callback.answer()

    await state.clear()
