"""DKP (Договор купли-продажи) document handlers."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.states import VehicleDocumentStates
from bot.ui.vehicles import get_back_to_vehicles_keyboard, get_yes_no_keyboard
from bot.utils import try_edit_text
from domain.models import DKP, VehicleDocument, VehicleDocumentType
from domain.services import get_service_factory

router = Router()


@router.callback_query(F.data.startswith("add_dkp_"))
async def callback_add_dkp(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle add DKP callback."""
    if not callback.data:
        await callback.answer("Ошибка: неверные данные")
        return

    vehicle_id = int(callback.data.split("_")[-1])
    await state.update_data(vehicle_id=vehicle_id)
    await state.set_state(VehicleDocumentStates.waiting_for_dkp_number)

    await try_edit_text(
        callback,
        "📝 <b>Добавление ДКП</b>\n\nВведите <b>номер</b> договора купли-продажи:\n\nПример: ДКП-2024-001",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(VehicleDocumentStates.waiting_for_dkp_number)
async def process_dkp_number(message: Message, state: FSMContext) -> None:
    """Process DKP number input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите номер договора.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    number = message.text.strip()
    await state.update_data(dkp_number=number)
    await state.set_state(VehicleDocumentStates.waiting_for_dkp_seller_name)

    await message.answer(
        "👤 <b>ФИО продавца</b>\n\nВведите ФИО продавца:\n\nПример: Иванов Иван Иванович",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )


@router.message(VehicleDocumentStates.waiting_for_dkp_seller_name)
async def process_dkp_seller_name(message: Message, state: FSMContext) -> None:
    """Process DKP seller name input."""
    if not message.text:
        await message.answer(
            "❌ <b>Ошибка</b>\n\nПожалуйста, введите ФИО продавца.\nПопробуйте еще раз:",
            parse_mode="HTML",
        )
        return

    seller_name = message.text.strip()
    await state.update_data(dkp_seller_name=seller_name)
    await state.set_state(VehicleDocumentStates.confirm_dkp)

    # Показываем подтверждение ДКП
    data = await state.get_data()

    confirm_text = (
        "✅ <b>Подтверждение данных ДКП</b>\n\n"
        f"<b>Номер договора:</b> {data['dkp_number']}\n"
        f"<b>Продавец:</b> {data['dkp_seller_name']}\n\n"
        "Сохранить ДКП?"
    )

    await message.answer(
        confirm_text,
        reply_markup=get_yes_no_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "yes", VehicleDocumentStates.confirm_dkp)
async def confirm_dkp_yes(callback: CallbackQuery, state: FSMContext) -> None:
    """Confirm DKP creation."""
    data = await state.get_data()

    # Создаем ДКП с минимальными данными
    dkp = DKP(
        contract_number=data["dkp_number"],
        seller_name=data["dkp_seller_name"],
    )

    # Создаем документ автомобиля
    vehicle_document = VehicleDocument(
        vehicle_id=data["vehicle_id"],
        document_type=VehicleDocumentType.DKP,
        document_data=dkp,
    )

    try:
        # Сохраняем в базу данных
        vehicle_document_service = await get_service_factory().get_vehicle_document_service()
        await vehicle_document_service.create_vehicle_document(vehicle_document)

        await state.clear()

        # Получаем профиль автомобиля и показываем его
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
            f"❌ <b>Ошибка</b>\n\nНе удалось сохранить ДКП: {str(e)}",
            reply_markup=get_back_to_vehicles_keyboard(),
            parse_mode="HTML",
        )

    await callback.answer()


@router.callback_query(F.data == "no", VehicleDocumentStates.confirm_dkp)
async def confirm_dkp_no(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel DKP creation."""
    await state.clear()
    await try_edit_text(
        callback,
        "❌ <b>Создание ДКП отменено</b>",
        reply_markup=get_back_to_vehicles_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()
