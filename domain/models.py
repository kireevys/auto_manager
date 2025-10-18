"""Domain models - dataclasses for business entities."""

import datetime
import re
from dataclasses import dataclass
from enum import StrEnum


class Phone:
    """Phone number with validation and formatting."""

    def __init__(self, phone: str) -> None:
        """
        Initialize phone number.

        Args:
            phone: Phone number in any format

        Raises:
            ValueError: If phone number cannot be normalized
        """
        self._normalized = self._normalize(phone)

    @staticmethod
    def _normalize(phone: str) -> str:
        """Normalize phone number to format: 79991234567."""
        # Убираем все символы кроме цифр
        digits = re.sub(r"[^\d]", "", phone.strip())

        # Если номер начинается с 8, заменяем на 7
        if digits.startswith("8"):
            digits = "7" + digits[1:]

        # Если номер начинается с +7, убираем +
        if digits.startswith("+7"):
            digits = "7" + digits[2:]

        # Если номер не начинается с 7, добавляем 7
        if not digits.startswith("7"):
            digits = "7" + digits

        # Проверяем длину (должно быть 11 цифр для российского номера)
        if len(digits) != 11:
            raise ValueError(f"Некорректный номер телефона: {phone}")

        return digits

    @property
    def normalized(self) -> str:
        """Get normalized phone number (79991234567)."""
        return self._normalized

    def __str__(self) -> str:
        """Format phone number for display (+7 (999) 123-45-67)."""
        if len(self._normalized) != 11 or not self._normalized.startswith("7"):
            return self._normalized  # Возвращаем как есть, если формат неожиданный

        return f"+7 ({self._normalized[1:4]}) {self._normalized[4:7]}-{self._normalized[7:9]}-{self._normalized[9:11]}"

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"Phone('{self._normalized}')"

    def __eq__(self, other: object) -> bool:
        """Compare phone numbers by normalized value."""
        if not isinstance(other, Phone):
            return False
        return self._normalized == other._normalized

    def __hash__(self) -> int:
        """Hash based on normalized value."""
        return hash(self._normalized)


class DocumentType(StrEnum):
    """Document type enumeration."""

    PASSPORT = "passport"
    DRIVER_LICENSE = "driver_license"


@dataclass(frozen=True)
class Passport:
    """Passport document model."""

    series: str  # 4 цифры
    number: str  # 6 цифр
    issued_by: str
    issued_date: datetime.date
    birth_place: str | None = None


@dataclass(frozen=True)
class DriverLicense:
    """Driver license document model."""

    series: str  # 4 цифры
    number: str  # 6 цифр
    issued_by: str
    issued_date: datetime.date
    expires_date: datetime.date
    categories: str | None = None  # "B", "B,C", etc.


@dataclass(frozen=True)
class ClientDocument:
    """Client document model."""

    client_id: int
    document_type: DocumentType
    document_data: Passport | DriverLicense


@dataclass(frozen=True)
class Client:
    """Client domain model."""

    # Обязательные поля
    first_name: str
    last_name: str
    phone: Phone

    # Опциональные поля
    middle_name: str | None = None
    email: str | None = None
    telegram_username: str | None = None

    def get_full_name(self) -> str:
        """Получить полное ФИО клиента."""
        parts = [self.last_name, self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        return " ".join(parts)


@dataclass(frozen=True)
class ClientProfile:
    """Client profile model for display."""

    id: int
    first_name: str
    last_name: str
    middle_name: str | None
    phone: Phone
    email: str | None
    telegram_username: str | None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    passport: Passport | None = None
    driver_license: DriverLicense | None = None

    def full_name(self) -> str:
        """Get full name."""
        parts = [self.last_name, self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        return " ".join(parts)

    def has_passport(self) -> bool:
        """Check if client has passport."""
        return self.passport is not None

    def has_driver_license(self) -> bool:
        """Check if client has driver license."""
        return self.driver_license is not None


@dataclass(frozen=True)
class Vehicle:
    """Vehicle domain model."""

    brand: str
    model: str
    year: int
    vin: str
    license_plate: str
    purchase_price: float  # Стоимость покупки автомобиля


@dataclass(frozen=True)
class VehicleProfile:
    """Vehicle profile model for display."""

    id: int
    brand: str
    model: str
    year: int
    vin: str
    license_plate: str
    purchase_price: float
    created_at: datetime.datetime
    updated_at: datetime.datetime
