"""Database schema and operations."""

import datetime

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import config

# Database metadata
metadata = MetaData()

# Tables definition
clients_table = Table(
    "clients",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("first_name", String(100), nullable=False),
    Column("last_name", String(100), nullable=False),
    Column("middle_name", String(100)),
    Column("phone", String(20), nullable=False, unique=True),
    Column("email", String(255)),
    Column("telegram_username", String(100)),
    Column("created_at", DateTime, default=datetime.datetime.now(datetime.UTC)),
    Column(
        "updated_at",
        DateTime,
        default=datetime.datetime.now(datetime.UTC),
        onupdate=datetime.datetime.now(datetime.UTC),
    ),
)

client_documents_table = Table(
    "client_documents",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("client_id", Integer, ForeignKey("clients.id"), nullable=False),
    Column("document_type", String(50), nullable=False),
    Column("document_data", JSON, nullable=False),  # Passport | DriverLicense
    Column("created_at", DateTime, default=datetime.datetime.now(datetime.UTC)),
)

vehicles_table = Table(
    "vehicles",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("brand", String(100), nullable=False),
    Column("model", String(100), nullable=False),
    Column("year", Integer, nullable=False),
    Column("vin", String(17), nullable=False, unique=True),
    Column("license_plate", String(20), nullable=False, unique=True),
    Column("purchase_price", Float, nullable=False),  # Стоимость покупки автомобиля
    Column("status", String(20), nullable=False, default="garage"),  # Статус автомобиля
    Column("created_at", DateTime, default=datetime.datetime.now(datetime.UTC)),
    Column(
        "updated_at",
        DateTime,
        default=datetime.datetime.now(datetime.UTC),
        onupdate=datetime.datetime.now(datetime.UTC),
    ),
)

contracts_table = Table(
    "contracts",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("contract_number", String(50), nullable=False, unique=True),
    Column("client_id", Integer, ForeignKey("clients.id"), nullable=False),
    Column("vehicle_id", Integer, ForeignKey("vehicles.id"), nullable=False),
    Column("monthly_payment", Float, nullable=False),
    Column("payment_day", Integer, nullable=False),  # День месяца для оплаты (1-31)
    Column("buyout_amount", Float, nullable=False),
    Column("created_at", DateTime, default=datetime.datetime.now(datetime.UTC)),
)


vehicle_documents_table = Table(
    "vehicle_documents",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("vehicle_id", Integer, ForeignKey("vehicles.id"), nullable=False),
    Column("document_type", String(50), nullable=False),
    Column("document_data", JSON, nullable=False),  # PTS | STS | DKP
    Column("created_at", DateTime, default=datetime.datetime.now(datetime.UTC)),
)


# Base class for SQLAlchemy models
Base = metadata


class DatabaseManager:
    """Database manager for async operations."""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.engine = create_async_engine(database_url)
        self.session_factory = async_sessionmaker(bind=self.engine, expire_on_commit=False)

    async def create_tables(self) -> None:
        """Create all tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(metadata.create_all)

    async def get_session(self) -> AsyncSession:
        """Get database session."""
        return self.session_factory(bind=self.engine)

    async def close(self) -> None:
        """Close database connection."""
        await self.engine.dispose()


# Global database manager instance
db_manager = DatabaseManager(config.database_url.replace("sqlite://", "sqlite+aiosqlite://"))
