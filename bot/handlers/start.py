"""Start handler and main menu."""

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards import get_main_menu_keyboard
from bot.ui.clients import get_clients_menu_keyboard
from bot.ui.vehicles import get_vehicles_menu_keyboard
from bot.utils import try_edit_text

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Handle /start command."""
    await state.clear()

    welcome_text = (
        "🚗 <b>Auto Manager Bot</b>\n\n"
        "Добро пожаловать в систему управления договорами аренды автомобилей с выкупом!\n\n"
    )

    await message.answer(welcome_text, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    """Handle /help command."""
    help_text = (
        "📖 <b>Справка по командам</b>\n\n"
        "Основные команды:\n"
        "• /start - Главное меню\n"
        "• /help - Эта справка\n"
        "• /cancel - Отменить текущее действие\n\n"
        "Навигация:\n"
        "• Используйте кнопки меню для навигации\n"
        "• Для отмены действия нажмите ❌ Отмена\n"
        "• Все данные сохраняются автоматически\n\n"
        "Поддержка:\n"
        "Если у вас возникли вопросы, обратитесь к администратору."
    )

    await message.answer(help_text, parse_mode="HTML")


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    """Handle /cancel command."""
    await state.clear()
    await message.answer(
        "❌ Действие отменено.\n\nВыберите новое действие в меню:",
        reply_markup=get_main_menu_keyboard(),
    )


@router.callback_query(F.data == "back_to_main")
async def callback_back_to_main(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle back to main menu callback."""
    await state.clear()

    match callback.message:
        case Message() as message:
            await message.edit_text(
                "🚗 <b>Auto Manager Bot</b>\n\n"
                "Добро пожаловать в систему управления договорами аренды автомобилей с выкупом!\n\n"
                "Выберите действие:",
                reply_markup=None,
                parse_mode="HTML",
            )
            await message.answer("Выберите действие:", reply_markup=get_main_menu_keyboard())
        case _:
            pass  # InaccessibleMessage или None - ничего не делаем
    await callback.answer()


@router.callback_query(F.data == "cancel")
async def callback_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle cancel callback."""
    await state.clear()
    await try_edit_text(callback, "❌ Действие отменено.", reply_markup=None)
    await callback.answer()


@router.message(F.text == "🚗 Автомобили")
async def handle_vehicles_button(message: Message, state: FSMContext) -> None:
    """Handle vehicles button."""
    await state.clear()
    await message.answer(
        "🚗 <b>Управление автомобилями</b>\n\nВыберите действие:",
        reply_markup=get_vehicles_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text == "👥 Клиенты")
async def handle_clients_menu(message: Message) -> None:
    """Handle clients menu button."""
    await message.answer(
        "👥 <b>Управление клиентами</b>\n\nВыберите действие:",
        reply_markup=get_clients_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text == "📋 Заключить договор")
async def handle_create_contract(message: Message, state: FSMContext) -> None:
    """Handle create contract button."""
    await state.clear()

    # Получаем список клиентов
    from domain.services import get_service_factory

    client_service = await get_service_factory().get_client_service()
    clients = await client_service.get_all_clients()

    if not clients:
        await message.answer(
            "❌ <b>Нет клиентов</b>\n\nСначала добавьте клиентов для заключения договора.",
            parse_mode="HTML",
        )
        return

    # Используем новые UI компоненты для договоров
    from bot.ui.contracts import get_contract_search_options_keyboard

    await message.answer(
        "👤 <b>Выбор клиента для договора</b>\n\nВыберите способ поиска клиента:",
        reply_markup=get_contract_search_options_keyboard(),
        parse_mode="HTML",
    )
