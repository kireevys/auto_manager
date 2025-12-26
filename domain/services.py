"""Domain services for business logic."""

import datetime
from dataclasses import asdict
from functools import lru_cache
from typing import Any

from sqlalchemy import insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker

from bot.utils import json_dumps
from domain.models import (
    Client,
    ClientProfile,
    Contract,
    DocumentType,
    DriverLicense,
    Passport,
    Phone,
    Vehicle,
    VehicleDocument,
    VehicleDocumentType,
    VehicleProfile,
    VehicleStatus,
)
from infrastructure.database import (
    client_documents_table,
    clients_table,
    contracts_table,
    db_manager,
    vehicle_documents_table,
    vehicles_table,
)


class ClientService:
    """Service for client operations."""

    def __init__(self, session_factory: async_sessionmaker) -> None:
        self.session_factory = session_factory

    async def create_client(self, client: Client) -> int:
        """Create a new client and return its ID."""
        async with self.session_factory() as session:
            try:
                query = (
                    insert(clients_table)
                    .values(
                        first_name=client.first_name,
                        last_name=client.last_name,
                        middle_name=client.middle_name,
                        phone=client.phone.normalized,
                        email=client.email,
                        telegram_username=client.telegram_username,
                    )
                    .returning(clients_table.c.id)
                )

                result = await session.execute(query)
                client_id: int = result.scalar_one()
                await session.commit()
                return client_id
            except IntegrityError as e:
                await session.rollback()
                if "UNIQUE constraint failed: clients.phone" in str(e):
                    raise ValueError(f"Клиент с номером телефона {str(client.phone)} уже существует") from None
                raise ValueError(f"Ошибка создания клиента: {e}") from e

    async def get_client_by_id(self, client_id: int) -> Client | None:
        """Get client by ID."""
        async with self.session_factory() as session:
            query = select(clients_table).where(clients_table.c.id == client_id)
            result = await session.execute(query)
            row = result.fetchone()

            if not row:
                return None

            return Client(
                id=row.id,
                first_name=row.first_name,
                last_name=row.last_name,
                middle_name=row.middle_name,
                phone=Phone(row.phone),
                email=row.email,
                telegram_username=row.telegram_username,
                created_at=row.created_at,
                updated_at=row.updated_at,
            )

    async def get_all_clients(self) -> list[Client]:
        """Get all clients."""
        async with self.session_factory() as session:
            query = select(clients_table).order_by(clients_table.c.last_name, clients_table.c.first_name)
            result = await session.execute(query)
            rows = result.fetchall()

            return [
                Client(
                    id=row.id,
                    first_name=row.first_name,
                    last_name=row.last_name,
                    middle_name=row.middle_name,
                    phone=Phone(row.phone),
                    email=row.email,
                    telegram_username=row.telegram_username,
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                )
                for row in rows
            ]

    async def search_clients(self, query: str) -> list[Client]:
        """Search clients by last name or phone."""
        normalized_query = query.strip()

        async with self.session_factory() as session:
            search_query = (
                select(clients_table)
                .where(
                    clients_table.c.last_name.like(f"%{normalized_query.capitalize()}%")
                    | clients_table.c.phone.like(f"%{normalized_query}%")
                )
                .order_by(clients_table.c.last_name, clients_table.c.first_name)
            )

            result = await session.execute(search_query)
            rows = result.fetchall()

            return [
                Client(
                    id=row.id,
                    first_name=row.first_name,
                    last_name=row.last_name,
                    middle_name=row.middle_name,
                    phone=Phone(row.phone),
                    email=row.email,
                    telegram_username=row.telegram_username,
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                )
                for row in rows
            ]

    async def get_client_profile(self, client_id: int) -> ClientProfile | None:
        """Get client profile with documents."""
        # Получаем данные клиента
        client_data = await self.get_client_by_id(client_id)
        if not client_data:
            return None

        # Получаем документы клиента
        documents = await self._get_client_documents(client_id)

        # Создаем объекты документов
        passport = None
        driver_license = None

        if documents.get("passport"):
            passport_data = documents["passport"]
            if passport_data:
                passport = Passport(
                    series=passport_data["series"],
                    number=passport_data["number"],
                    issued_by=passport_data["issued_by"],
                    issued_date=datetime.date.fromisoformat(passport_data["issued_date"]),
                    birth_place=passport_data.get("birth_place"),
                )

        if documents.get("license"):
            license_data = documents["license"]
            if license_data:
                driver_license = DriverLicense(
                    series=license_data["series"],
                    number=license_data["number"],
                    issued_by=license_data["issued_by"],
                    issued_date=datetime.date.fromisoformat(license_data["issued_date"]),
                    expires_date=datetime.date.fromisoformat(license_data["expires_date"]),
                    categories=license_data.get("categories"),
                )

        if not client_data.id or not client_data.created_at or not client_data.updated_at:
            return None

        return ClientProfile(
            id=client_data.id,
            first_name=client_data.first_name,
            last_name=client_data.last_name,
            middle_name=client_data.middle_name,
            phone=client_data.phone,
            email=client_data.email,
            telegram_username=client_data.telegram_username,
            created_at=client_data.created_at,
            updated_at=client_data.updated_at,
            passport=passport,
            driver_license=driver_license,
        )

    async def _get_client_documents(self, client_id: int) -> dict[str, dict[str, Any] | None]:
        """Get all documents for a client."""
        async with self.session_factory() as session:
            query = select(client_documents_table).where(client_documents_table.c.client_id == client_id)
            result = await session.execute(query)
            rows = result.fetchall()

            documents: dict[str, dict[str, Any] | None] = {"passport": None, "license": None}

            for row in rows:
                if row.document_type == DocumentType.PASSPORT:
                    documents["passport"] = row.document_data
                elif row.document_type == DocumentType.DRIVER_LICENSE:
                    documents["license"] = row.document_data

            return documents


class DocumentService:
    """Service for document operations."""

    def __init__(self, session_factory: async_sessionmaker) -> None:
        self.session_factory = session_factory

    async def create_passport(self, client_id: int, passport: Passport) -> int:
        """Create a passport document for client."""
        async with self.session_factory() as session:
            query = (
                insert(client_documents_table)
                .values(
                    client_id=client_id,
                    document_type=DocumentType.PASSPORT,
                    document_data={
                        "series": passport.series,
                        "number": passport.number,
                        "issued_by": passport.issued_by,
                        "issued_date": passport.issued_date.isoformat(),
                        "birth_place": passport.birth_place,
                    },
                )
                .returning(client_documents_table.c.id)
            )

            result = await session.execute(query)
            document_id: int = result.scalar_one()
            await session.commit()
            return document_id

    async def create_driver_license(self, client_id: int, license_doc: DriverLicense) -> int:
        """Create a driver license document for client."""
        async with self.session_factory() as session:
            query = (
                insert(client_documents_table)
                .values(
                    client_id=client_id,
                    document_type=DocumentType.DRIVER_LICENSE,
                    document_data={
                        "series": license_doc.series,
                        "number": license_doc.number,
                        "issued_by": license_doc.issued_by,
                        "issued_date": license_doc.issued_date.isoformat(),
                        "expires_date": license_doc.expires_date.isoformat(),
                        "categories": license_doc.categories,
                    },
                )
                .returning(client_documents_table.c.id)
            )

            result = await session.execute(query)
            document_id: int = result.scalar_one()
            await session.commit()
            return document_id

    async def has_passport(self, client_id: int) -> bool:
        """Check if client has passport."""
        async with self.session_factory() as session:
            query = select(client_documents_table.c.id).where(
                client_documents_table.c.client_id == client_id,
                client_documents_table.c.document_type == DocumentType.PASSPORT,
            )
            result = await session.execute(query)
            return result.fetchone() is not None

    async def has_driver_license(self, client_id: int) -> bool:
        """Check if client has driver license."""
        async with self.session_factory() as session:
            query = select(client_documents_table.c.id).where(
                client_documents_table.c.client_id == client_id,
                client_documents_table.c.document_type == DocumentType.DRIVER_LICENSE,
            )
            result = await session.execute(query)
            return result.fetchone() is not None


class VehicleService:
    """Service for vehicle operations."""

    def __init__(self, session_factory: async_sessionmaker) -> None:
        self.session_factory = session_factory

    async def create_vehicle(self, vehicle: Vehicle) -> int:
        """Create a new vehicle and return its ID."""
        async with self.session_factory() as session:
            try:
                query = (
                    insert(vehicles_table)
                    .values(
                        brand=vehicle.brand,
                        model=vehicle.model,
                        year=vehicle.year,
                        vin=vehicle.vin,
                        license_plate=vehicle.license_plate,
                        purchase_price=vehicle.purchase_price,
                        status=vehicle.status.value,
                    )
                    .returning(vehicles_table.c.id)
                )

                result = await session.execute(query)
                vehicle_id: int = result.scalar_one()
                await session.commit()
                return vehicle_id
            except IntegrityError as e:
                await session.rollback()
                if "UNIQUE constraint failed: vehicles.vin" in str(e):
                    raise ValueError(f"Автомобиль с VIN {vehicle.vin} уже существует") from None
                elif "UNIQUE constraint failed: vehicles.license_plate" in str(e):
                    raise ValueError(f"Автомобиль с госномером {vehicle.license_plate} уже существует") from None
                raise ValueError(f"Ошибка создания автомобиля: {e}") from e

    async def get_vehicle_by_id(self, vehicle_id: int) -> Vehicle | None:
        """Get vehicle by ID."""
        async with self.session_factory() as session:
            query = select(vehicles_table).where(vehicles_table.c.id == vehicle_id)
            result = await session.execute(query)
            row = result.fetchone()

            if not row:
                return None

            return Vehicle(
                id=row.id,
                brand=row.brand,
                model=row.model,
                year=row.year,
                vin=row.vin,
                license_plate=row.license_plate,
                purchase_price=row.purchase_price,
                status=VehicleStatus(row.status),
                created_at=row.created_at,
                updated_at=row.updated_at,
            )

    async def get_vehicle_by_vin(self, vin: str) -> dict[str, Any] | None:
        """Get vehicle by VIN."""
        async with self.session_factory() as session:
            query = select(vehicles_table).where(vehicles_table.c.vin == vin)
            result = await session.execute(query)
            row = result.fetchone()

            if not row:
                return None

            return {
                "id": row.id,
                "brand": row.brand,
                "model": row.model,
                "year": row.year,
                "vin": row.vin,
                "license_plate": row.license_plate,
                "purchase_price": row.purchase_price,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }

    async def get_vehicle_by_license_plate(self, license_plate: str) -> dict[str, Any] | None:
        """Get vehicle by license plate."""
        async with self.session_factory() as session:
            query = select(vehicles_table).where(vehicles_table.c.license_plate == license_plate)
            result = await session.execute(query)
            row = result.fetchone()

            if not row:
                return None

            return {
                "id": row.id,
                "brand": row.brand,
                "model": row.model,
                "year": row.year,
                "vin": row.vin,
                "license_plate": row.license_plate,
                "purchase_price": row.purchase_price,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }

    async def get_all_vehicles(self) -> list[Vehicle]:
        """Get all vehicles."""
        async with self.session_factory() as session:
            query = select(vehicles_table).order_by(vehicles_table.c.brand, vehicles_table.c.model)
            result = await session.execute(query)
            rows = result.fetchall()

            return [
                Vehicle(
                    id=row.id,
                    brand=row.brand,
                    model=row.model,
                    year=row.year,
                    vin=row.vin,
                    license_plate=row.license_plate,
                    purchase_price=row.purchase_price,
                    status=VehicleStatus(row.status),
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                )
                for row in rows
            ]

    async def search_vehicles(self, query: str) -> list[Vehicle]:
        """Search vehicles by brand, model, or license plate."""
        normalized_query = query.strip()

        async with self.session_factory() as session:
            search_query = (
                select(vehicles_table)
                .where(
                    vehicles_table.c.brand.like(f"%{normalized_query}%")
                    | vehicles_table.c.model.like(f"%{normalized_query}%")
                    | vehicles_table.c.license_plate.like(f"%{normalized_query}%")
                )
                .order_by(vehicles_table.c.brand, vehicles_table.c.model)
            )

            result = await session.execute(search_query)
            rows = result.fetchall()

            return [
                Vehicle(
                    id=row.id,
                    brand=row.brand,
                    model=row.model,
                    year=row.year,
                    vin=row.vin,
                    license_plate=row.license_plate,
                    purchase_price=row.purchase_price,
                    status=VehicleStatus(row.status),
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                )
                for row in rows
            ]

    async def get_vehicle_profile(self, vehicle_id: int) -> VehicleProfile | None:
        """Get vehicle profile by ID."""
        vehicle_data = await self.get_vehicle_by_id(vehicle_id)
        if not vehicle_data:
            return None

        if not vehicle_data.id or not vehicle_data.created_at or not vehicle_data.updated_at:
            return None

        return VehicleProfile(
            id=vehicle_data.id,
            brand=vehicle_data.brand,
            model=vehicle_data.model,
            year=vehicle_data.year,
            vin=vehicle_data.vin,
            license_plate=vehicle_data.license_plate,
            purchase_price=vehicle_data.purchase_price,
            created_at=vehicle_data.created_at,
            updated_at=vehicle_data.updated_at,
        )

    async def update_vehicle_status(self, vehicle_id: int, status: str) -> None:
        """Update vehicle status."""
        async with self.session_factory() as session:
            query = update(vehicles_table).where(vehicles_table.c.id == vehicle_id).values(status=status)
            await session.execute(query)
            await session.commit()


class VehicleDocumentService:
    """Service for vehicle document operations."""

    def __init__(self, session_factory: async_sessionmaker) -> None:
        self.session_factory = session_factory

    async def create_vehicle_document(self, vehicle_document: VehicleDocument) -> int:
        """Create a new vehicle document and return its ID."""
        async with self.session_factory() as session:
            try:
                # Serialize document data for JSON storage
                serialized_data = json_dumps(asdict(vehicle_document.document_data))

                query = (
                    insert(vehicle_documents_table)
                    .values(
                        vehicle_id=vehicle_document.vehicle_id,
                        document_type=vehicle_document.document_type.value,
                        document_data=serialized_data,
                    )
                    .returning(vehicle_documents_table.c.id)
                )

                result = await session.execute(query)
                document_id: int = result.scalar_one()
                await session.commit()
                return document_id
            except IntegrityError as e:
                await session.rollback()
                raise ValueError(f"Ошибка создания документа: {e}") from e

    async def get_vehicle_documents(self, vehicle_id: int) -> list[dict[str, Any]]:
        """Get all documents for a vehicle."""
        async with self.session_factory() as session:
            query = (
                select(vehicle_documents_table)
                .where(vehicle_documents_table.c.vehicle_id == vehicle_id)
                .order_by(vehicle_documents_table.c.created_at)
            )
            result = await session.execute(query)
            rows = result.fetchall()

            return [
                {
                    "id": row.id,
                    "vehicle_id": row.vehicle_id,
                    "document_type": row.document_type,
                    "document_data": row.document_data,
                    "created_at": row.created_at,
                }
                for row in rows
            ]

    async def get_vehicle_document_by_id(self, document_id: int) -> dict[str, Any] | None:
        """Get vehicle document by ID."""
        async with self.session_factory() as session:
            query = select(vehicle_documents_table).where(vehicle_documents_table.c.id == document_id)
            result = await session.execute(query)
            row = result.fetchone()

            if not row:
                return None

            return {
                "id": row.id,
                "vehicle_id": row.vehicle_id,
                "document_type": row.document_type,
                "document_data": row.document_data,
                "created_at": row.created_at,
            }

    async def has_document_type(self, vehicle_id: int, document_type: VehicleDocumentType) -> bool:
        """Check if vehicle has specific document type."""
        async with self.session_factory() as session:
            query = select(vehicle_documents_table).where(
                vehicle_documents_table.c.vehicle_id == vehicle_id,
                vehicle_documents_table.c.document_type == document_type.value,
            )
            result = await session.execute(query)
            return result.fetchone() is not None


class ContractService:
    """Service for contract management."""

    def __init__(self, session_factory: async_sessionmaker) -> None:
        self._session_factory = session_factory

    async def create_contract(self, contract: Contract) -> int:
        """Create a new contract and return its ID."""
        async with self._session_factory() as session:
            query = (
                insert(contracts_table)
                .values(
                    contract_number=contract.contract_number,
                    client_id=contract.client_id,
                    vehicle_id=contract.vehicle_id,
                    monthly_payment=contract.monthly_payment,
                    payment_day=contract.payment_day,
                    buyout_amount=contract.buyout_amount,
                    created_at=contract.created_at,
                )
                .returning(contracts_table.c.id)
            )
            result = await session.execute(query)
            contract_id: int = result.scalar_one()
            await session.commit()
            return contract_id

    async def get_contracts_by_client(self, client_id: int) -> list[dict[str, Any]]:
        """Get all contracts for a client."""
        async with self._session_factory() as session:
            result = await session.execute(select(contracts_table).where(contracts_table.c.client_id == client_id))
            return [dict(row._mapping) for row in result.fetchall()]

    async def get_contracts_by_vehicle(self, vehicle_id: int) -> list[dict[str, Any]]:
        """Get all contracts for a vehicle."""
        async with self._session_factory() as session:
            result = await session.execute(select(contracts_table).where(contracts_table.c.vehicle_id == vehicle_id))
            return [dict(row._mapping) for row in result.fetchall()]


class ServiceFactory:
    """Factory for creating services with session management."""

    def __init__(self) -> None:
        self._session_factory = db_manager.session_factory

    async def get_client_service(self) -> ClientService:
        """Get ClientService with managed session."""
        return ClientService(self._session_factory)

    async def get_document_service(self) -> DocumentService:
        """Get DocumentService with managed session."""
        return DocumentService(self._session_factory)

    async def get_vehicle_service(self) -> VehicleService:
        """Get VehicleService with managed session."""
        return VehicleService(self._session_factory)

    async def get_vehicle_document_service(self) -> VehicleDocumentService:
        """Get VehicleDocumentService with managed session."""
        return VehicleDocumentService(self._session_factory)

    async def get_contract_service(self) -> ContractService:
        """Get ContractService with managed session."""
        return ContractService(self._session_factory)


@lru_cache(maxsize=1)
def get_service_factory() -> ServiceFactory:
    """Get cached service factory instance."""
    return ServiceFactory()
