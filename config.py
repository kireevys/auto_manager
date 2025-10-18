import logging
import os
from dataclasses import dataclass

from dotenv import load_dotenv

logger = logging.getLogger(__name__)
load_dotenv()


@dataclass
class Config:
    """Application configuration."""

    # Bot configuration
    bot_token: str
    admin_user_ids: list[int]

    # Database configuration
    database_url: str = "sqlite:///./auto_manager.db"

    # Telegram configuration
    telegram_api_id: int | None = None
    telegram_api_hash: str | None = None

    @classmethod
    def from_env(cls) -> "Config":
        """Create config from environment variables."""
        bot_token = os.getenv("BOT_TOKEN", "test_token")

        # Parse admin user IDs from comma-separated string
        admin_ids_str = os.getenv("ADMIN_USER_IDS", "")
        admin_user_ids = []
        if admin_ids_str:
            try:
                admin_user_ids = [int(x.strip()) for x in admin_ids_str.split(",") if x.strip()]
            except ValueError as e:
                raise ValueError("ADMIN_USER_IDS must contain valid comma-separated integers") from e

        if not admin_user_ids:
            raise ValueError("At least one admin user ID must be provided")
        logger.info(admin_user_ids)

        return cls(
            bot_token=bot_token,
            admin_user_ids=admin_user_ids,
            database_url=os.getenv("DATABASE_URL", "sqlite:///./auto_manager.db"),
            telegram_api_id=int(os.getenv("TELEGRAM_API_ID", "0")) or None if os.getenv("TELEGRAM_API_ID") else None,
            telegram_api_hash=os.getenv("TELEGRAM_API_HASH"),
        )

    def is_admin(self, user_id: int) -> bool:
        """Check if user is admin."""
        return user_id in self.admin_user_ids


# Global config instance
config = Config.from_env()
