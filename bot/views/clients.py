"""Client views for Telegram bot."""

from aiogram.types import CallbackQuery

from bot.ui.clients import get_client_profile_keyboard
from bot.utils import try_edit_text
from domain.models import ClientProfile


async def show_client_profile(callback: CallbackQuery, profile: ClientProfile) -> None:
    """Show client profile by ID."""
    # Формируем текст профиля
    profile_text = (
        f"👤 <b>Профиль клиента</b>\n\n"
        f"<b>ФИО:</b> {profile.full_name()}\n"
        f"<b>Телефон:</b> {str(profile.phone)}\n"
        f"<b>Email:</b> {profile.email or 'Не указан'}\n"
        f"<b>Telegram:</b> {profile.telegram_username or 'Не указан'}\n"
        f"<b>Дата создания:</b> {profile.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        f"<b>📄 Документы:</b>\n"
    )

    # Добавляем информацию о документах
    if profile.passport:
        profile_text += f"Паспорт: {profile.passport.series} {profile.passport.number}\n"
    else:
        profile_text += "Паспорт: не добавлен\n"

    if profile.driver_license:
        profile_text += f"ВУ: {profile.driver_license.series} {profile.driver_license.number}\n"
    else:
        profile_text += "ВУ: не добавлен\n"

    await try_edit_text(
        callback,
        profile_text,
        reply_markup=get_client_profile_keyboard(
            profile.id, has_passport=profile.has_passport(), has_driver_license=profile.has_driver_license()
        ),
    )
    await callback.answer()
