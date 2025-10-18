"""Tests for client handlers."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.handlers.clients import (
    callback_add_client,
    callback_back_to_clients,
    callback_change_phone,
    confirm_client_yes,
    process_client_phone,
)
from bot.states import ClientStates
from domain.models import ClientProfile, Phone


class TestClientHandlers:
    """Test cases for client handlers."""

    @pytest.fixture
    def mock_callback(self) -> MagicMock:
        """Create mock CallbackQuery."""
        callback = MagicMock(spec=CallbackQuery)
        message = MagicMock(spec=Message)
        message.edit_text = AsyncMock()
        callback.message = message
        callback.answer = AsyncMock()
        return callback

    @pytest.fixture
    def mock_message(self) -> MagicMock:
        """Create mock Message."""
        message = MagicMock(spec=Message)
        message.text = "+7 (999) 123-45-67"
        message.answer = AsyncMock()
        return message

    @pytest.fixture
    def mock_state(self) -> MagicMock:
        """Create mock FSMContext."""
        state = MagicMock(spec=FSMContext)
        state.set_state = AsyncMock()
        state.get_data = AsyncMock(
            return_value={
                "first_name": "Иван",
                "last_name": "Иванов",
                "middle_name": "Иванович",
                "email": "ivan@example.com",
                "telegram_username": "@ivan_ivanov",
                "phone": Phone("+7 (999) 123-45-67"),
            }
        )
        state.update_data = AsyncMock()
        state.clear = AsyncMock()
        return state

    @pytest.fixture
    def mock_client_service(self) -> MagicMock:
        """Create mock ClientService."""
        service = MagicMock()
        service.create_client = AsyncMock()
        return service

    @pytest.mark.asyncio
    async def test_callback_add_client(self, mock_callback: MagicMock, mock_state: MagicMock) -> None:
        """Test add client callback."""
        await callback_add_client(mock_callback, mock_state)

        mock_state.set_state.assert_called_once_with(ClientStates.waiting_for_full_name)
        mock_callback.message.edit_text.assert_called_once()
        mock_callback.answer.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_client_phone_success(self, mock_message: MagicMock, mock_state: MagicMock) -> None:
        """Test successful phone processing."""
        await process_client_phone(mock_message, mock_state)

        mock_state.update_data.assert_called_once()
        mock_state.set_state.assert_called_once_with(ClientStates.confirm_client)
        mock_message.answer.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_client_phone_invalid(self, mock_state: MagicMock) -> None:
        """Test phone processing with invalid phone."""
        message = MagicMock(spec=Message)
        message.text = "invalid phone"
        message.answer = AsyncMock()

        await process_client_phone(message, mock_state)

        # Should show error message
        message.answer.assert_called_once()
        args = message.answer.call_args[0]
        assert "Ошибка" in args[0]

    @pytest.mark.asyncio
    async def test_confirm_client_yes_success(
        self, mock_callback: MagicMock, mock_state: MagicMock, mock_client_service: MagicMock
    ) -> None:
        """Test successful client confirmation."""
        # Setup mock data
        mock_state.get_data.return_value = {
            "first_name": "Иван",
            "last_name": "Иванов",
            "middle_name": "Иванович",
            "phone": Phone("+7 (999) 123-45-67"),
            "email": "ivan@example.com",
            "telegram_username": "ivanov",
        }
        mock_client_service.create_client.return_value = 1
        mock_client_service.get_client_profile = AsyncMock(
            return_value=ClientProfile(
                id=1,
                first_name="Иван",
                last_name="Иванов",
                middle_name="Иванович",
                phone=Phone("+7 (999) 123-45-67"),
                email="ivan@example.com",
                telegram_username="ivanov",
                created_at=datetime(2024, 1, 1, 0, 0, 0),
                updated_at=datetime(2024, 1, 1, 0, 0, 0),
                passport=None,
                driver_license=None,
            )
        )

        # Mock the service factory
        mock_factory = MagicMock()
        mock_factory.get_client_service = AsyncMock(return_value=mock_client_service)

        with pytest.MonkeyPatch().context() as m:
            m.setattr("bot.handlers.clients.get_service_factory", lambda: mock_factory)

            await confirm_client_yes(mock_callback, mock_state)

        mock_client_service.create_client.assert_called_once()
        mock_client_service.get_client_profile.assert_called_once_with(1)
        mock_state.clear.assert_called_once()
        assert mock_callback.answer.call_count == 2  # Один раз в confirm_client_yes, один раз в show_client_profile

    @pytest.mark.asyncio
    async def test_confirm_client_yes_duplicate_phone(
        self, mock_callback: MagicMock, mock_state: MagicMock, mock_client_service: MagicMock
    ) -> None:
        """Test client confirmation with duplicate phone."""
        # Setup mock data
        mock_state.get_data.return_value = {
            "first_name": "Иван",
            "last_name": "Иванов",
            "phone": Phone("+7 (999) 123-45-67"),
        }

        # Mock service to raise ValueError for duplicate phone
        mock_client_service.create_client.side_effect = ValueError(
            "Клиент с номером телефона +7 (999) 123-45-67 уже существует"
        )

        # Mock the service factory
        mock_factory = MagicMock()
        mock_factory.get_client_service = AsyncMock(return_value=mock_client_service)

        with pytest.MonkeyPatch().context() as m:
            m.setattr("bot.handlers.clients.get_service_factory", lambda: mock_factory)

            await confirm_client_yes(mock_callback, mock_state)

        # Verify that service was called and error was handled
        mock_client_service.create_client.assert_called_once()
        mock_state.set_state.assert_called_once_with(ClientStates.duplicate_phone_action)

        # Verify that some message was sent (either edit_text or answer)
        assert mock_callback.message.edit_text.called or mock_callback.answer.called
        mock_callback.answer.assert_called_once()

    @pytest.mark.asyncio
    async def test_callback_change_phone(self, mock_callback: MagicMock, mock_state: MagicMock) -> None:
        """Test change phone callback."""
        await callback_change_phone(mock_callback, mock_state)

        mock_state.set_state.assert_called_once_with(ClientStates.waiting_for_phone)
        mock_callback.message.edit_text.assert_called_once()
        mock_callback.answer.assert_called_once()

    @pytest.mark.asyncio
    async def test_callback_back_to_clients(self, mock_callback: MagicMock, mock_state: MagicMock) -> None:
        """Test back to clients menu callback."""
        await callback_back_to_clients(mock_callback, mock_state)

        mock_state.clear.assert_called_once()
        mock_callback.message.edit_text.assert_called_once()
        mock_callback.answer.assert_called_once()

    @pytest.mark.asyncio
    async def test_phone_validation_in_handler(self, mock_state: MagicMock) -> None:
        """Test phone validation in the handler."""
        # Test valid phone formats
        valid_phones = [
            "+7 (999) 123-45-67",
            "79991234567",
            "8 999 123 45 67",
            "+79991234567",
        ]

        for phone_text in valid_phones:
            message = MagicMock(spec=Message)
            message.text = phone_text
            message.answer = AsyncMock()

            await process_client_phone(message, mock_state)

            # Should succeed (no error message)
            call_args = message.answer.call_args[0] if message.answer.called else None
            if call_args:
                assert "Ошибка" not in call_args[0]

    @pytest.mark.asyncio
    async def test_phone_validation_invalid_formats(self, mock_state: MagicMock) -> None:
        """Test phone validation with invalid formats."""
        invalid_phones = [
            "123",  # Too short
            "abc",  # Not a number
            "+1 234 567 8900",  # Not Russian
            "",  # Empty
        ]

        for phone_text in invalid_phones:
            message = MagicMock(spec=Message)
            message.text = phone_text
            message.answer = AsyncMock()

            await process_client_phone(message, mock_state)

            # Should show error message
            call_args = message.answer.call_args[0]
            assert "Ошибка" in call_args[0] or "Некорректный номер" in call_args[0]
