"""Tests for configuration module."""

import os
from unittest.mock import patch

import pytest

from config import Config


class TestConfig:
    """Test cases for Config class."""

    def test_from_env_with_single_admin(self) -> None:
        """Test config creation with single admin ID."""
        with patch.dict(
            os.environ,
            {
                "BOT_TOKEN": "test_token",
                "ADMIN_USER_IDS": "123456789",
            },
        ):
            config = Config.from_env()

            assert config.bot_token == "test_token"
            assert config.admin_user_ids == [123456789]
            assert config.database_url == "sqlite:///./auto_manager.db"
            assert config.telegram_api_id is None
            assert config.telegram_api_hash == ""

    def test_from_env_with_multiple_admins(self) -> None:
        """Test config creation with multiple admin IDs."""
        with patch.dict(
            os.environ,
            {
                "BOT_TOKEN": "test_token",
                "ADMIN_USER_IDS": "123456789,987654321,555666777",
            },
        ):
            config = Config.from_env()

            assert config.bot_token == "test_token"
            assert config.admin_user_ids == [123456789, 987654321, 555666777]

    def test_from_env_with_whitespace_in_admin_ids(self) -> None:
        """Test config creation with whitespace in admin IDs."""
        with patch.dict(
            os.environ,
            {
                "BOT_TOKEN": "test_token",
                "ADMIN_USER_IDS": " 123456789 , 987654321 , 555666777 ",
            },
        ):
            config = Config.from_env()

            assert config.admin_user_ids == [123456789, 987654321, 555666777]

    def test_from_env_with_empty_admin_ids(self) -> None:
        """Test config creation with empty admin IDs."""
        with patch.dict(
            os.environ,
            {
                "BOT_TOKEN": "test_token",
                "ADMIN_USER_IDS": "",
            },
        ):
            with pytest.raises(ValueError, match="At least one admin user ID must be provided"):
                Config.from_env()

    def test_from_env_with_invalid_admin_ids(self) -> None:
        """Test config creation with invalid admin IDs."""
        with patch.dict(
            os.environ,
            {
                "BOT_TOKEN": "test_token",
                "ADMIN_USER_IDS": "123456789,invalid,987654321",
            },
        ):
            with pytest.raises(ValueError, match="ADMIN_USER_IDS must contain valid comma-separated integers"):
                Config.from_env()

    def test_from_env_with_custom_database_url(self) -> None:
        """Test config creation with custom database URL."""
        with patch.dict(
            os.environ,
            {
                "BOT_TOKEN": "test_token",
                "ADMIN_USER_IDS": "123456789",
                "DATABASE_URL": "postgresql://user:pass@localhost/db",
            },
        ):
            config = Config.from_env()

            assert config.database_url == "postgresql://user:pass@localhost/db"

    def test_from_env_with_telegram_api_credentials(self) -> None:
        """Test config creation with Telegram API credentials."""
        with patch.dict(
            os.environ,
            {
                "BOT_TOKEN": "test_token",
                "ADMIN_USER_IDS": "123456789",
                "TELEGRAM_API_ID": "12345",
                "TELEGRAM_API_HASH": "abcdef1234567890",
            },
        ):
            config = Config.from_env()

            assert config.telegram_api_id == 12345
            assert config.telegram_api_hash == "abcdef1234567890"

    def test_from_env_with_empty_telegram_api_id(self) -> None:
        """Test config creation with empty Telegram API ID."""
        with patch.dict(
            os.environ,
            {
                "BOT_TOKEN": "test_token",
                "ADMIN_USER_IDS": "123456789",
                "TELEGRAM_API_ID": "",
                "TELEGRAM_API_HASH": "abcdef1234567890",
            },
        ):
            config = Config.from_env()

            assert config.telegram_api_id is None
            assert config.telegram_api_hash == "abcdef1234567890"

    def test_is_admin_with_valid_admin(self) -> None:
        """Test is_admin method with valid admin ID."""
        config = Config(
            bot_token="test_token",
            admin_user_ids=[123456789, 987654321],
        )

        assert config.is_admin(123456789) is True
        assert config.is_admin(987654321) is True

    def test_is_admin_with_invalid_admin(self) -> None:
        """Test is_admin method with invalid admin ID."""
        config = Config(
            bot_token="test_token",
            admin_user_ids=[123456789, 987654321],
        )

        assert config.is_admin(555666777) is False
        assert config.is_admin(0) is False
        assert config.is_admin(-1) is False

    def test_default_values(self) -> None:
        """Test default values in config."""
        config = Config(
            bot_token="test_token",
            admin_user_ids=[123456789],
        )

        assert config.database_url == "sqlite:///./auto_manager.db"
        assert config.telegram_api_id is None
        assert config.telegram_api_hash is None
