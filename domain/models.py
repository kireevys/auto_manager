"""Domain models - dataclasses for business entities."""

import datetime
import re
from dataclasses import dataclass
from enum import StrEnum


class VehicleStatus(StrEnum):
    """Vehicle status enumeration."""

    GARAGE = "garage"  # В гараже
    RENTED = "rented"  # В аренде
    SOLD = "sold"  # Выкуплен
    REPAIR = "repair"  # В ремонте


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


class VehicleDocumentType(StrEnum):
    """Vehicle document type enumeration."""

    PTS = "pts"  # Паспорт транспортного средства
    STS = "sts"  # Свидетельство о регистрации транспортного средства
    DKP = "dkp"  # Договор купли-продажи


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
class PTS:
    """PTS (Паспорт транспортного средства) document model."""

    series: str  # 2 цифры + пробел + 2 буквы (например: "77 УН")
    number: str  # 6 цифр
    issued_by: str
    issued_date: datetime.date
    vehicle_mark: str
    vehicle_model: str
    year: int
    vin: str
    engine_number: str | None = None
    body_number: str | None = None
    color: str | None = None


@dataclass(frozen=True)
class STS:
    """STS (Свидетельство о регистрации транспортного средства) document model."""

    series: str  # 2 буквы
    number: str  # 6 цифр
    issued_by: str
    issued_date: datetime.date
    registration_date: datetime.date
    vehicle_mark: str
    vehicle_model: str
    year: int
    vin: str
    license_plate: str
    owner_name: str
    owner_address: str
    engine_number: str | None = None
    body_number: str | None = None
    color: str | None = None


@dataclass(frozen=True)
class DKP:
    """DKP (Договор купли-продажи) document model."""

    contract_number: str
    seller_name: str


@dataclass(frozen=True)
class Contract:
    """Contract (rent-to-own) domain model."""

    contract_number: str
    client_id: int
    vehicle_id: int
    monthly_payment: float
    payment_day: int  # День месяца для оплаты (1-31)
    buyout_amount: float
    created_at: datetime.datetime


@dataclass(frozen=True)
class VehicleDocument:
    """Vehicle document model."""

    vehicle_id: int
    document_type: VehicleDocumentType
    document_data: PTS | STS | DKP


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

    # Системные поля
    id: int | None = None
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None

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
    status: VehicleStatus = VehicleStatus.GARAGE

    # Системные поля
    id: int | None = None
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None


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
