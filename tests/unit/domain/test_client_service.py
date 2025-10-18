"""Tests for ClientService."""

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from domain.models import Client, Phone
from domain.services import ClientService


class TestClientService:
    """Test cases for ClientService."""

    @pytest.fixture
    def client_service(self, session_factory: async_sessionmaker) -> ClientService:
        """Create ClientService instance."""
        return ClientService(session_factory)

    @pytest.fixture
    def sample_client(self) -> Client:
        """Create sample client."""
        return Client(
            first_name="Иван",
            last_name="Иванов",
            middle_name="Иванович",
            phone=Phone("+7 (999) 123-45-67"),
            email="ivan@example.com",
            telegram_username="ivanov",
        )

    @pytest.fixture
    def another_client(self) -> Client:
        """Create another client with different phone."""
        return Client(
            first_name="Петр",
            last_name="Петров",
            middle_name="Петрович",
            phone=Phone("+7 (888) 555-66-77"),
            email="petrov@example.com",
            telegram_username="petrov",
        )

    @pytest.fixture
    def duplicate_phone_client(self) -> Client:
        """Create client with duplicate phone."""
        return Client(
            first_name="Анна",
            last_name="Аннова",
            middle_name="Анновна",
            phone=Phone("+7 (999) 123-45-67"),  # Same phone as sample_client
            email="annova@example.com",
            telegram_username="annova",
        )

    @pytest.mark.asyncio
    async def test_create_client_success(self, client_service: ClientService, sample_client: Client) -> None:
        """Test successful client creation."""
        client_id = await client_service.create_client(sample_client)

        assert isinstance(client_id, int)
        assert client_id > 0

    @pytest.mark.asyncio
    async def test_create_client_duplicate_phone(
        self, client_service: ClientService, sample_client: Client, duplicate_phone_client: Client
    ) -> None:
        """Test client creation with duplicate phone number."""
        # Create first client
        await client_service.create_client(sample_client)

        # Try to create second client with same phone
        with pytest.raises(ValueError, match="Клиент с номером телефона \\+7 \\(999\\) 123-45-67 уже существует"):
            await client_service.create_client(duplicate_phone_client)

    @pytest.mark.asyncio
    async def test_create_client_different_phones(
        self, client_service: ClientService, sample_client: Client, another_client: Client
    ) -> None:
        """Test creating clients with different phone numbers."""
        # Create first client
        client_id1 = await client_service.create_client(sample_client)

        # Create second client with different phone
        client_id2 = await client_service.create_client(another_client)

        assert client_id1 != client_id2
        assert client_id1 > 0
        assert client_id2 > 0

    @pytest.mark.asyncio
    async def test_get_client_by_id(self, client_service: ClientService, sample_client: Client) -> None:
        """Test getting client by ID."""
        client_id = await client_service.create_client(sample_client)

        client_data = await client_service.get_client_by_id(client_id)

        assert client_data is not None
        assert client_data["id"] == client_id
        assert client_data["first_name"] == "Иван"
        assert client_data["last_name"] == "Иванов"
        assert client_data["middle_name"] == "Иванович"
        assert isinstance(client_data["phone"], Phone)
        assert str(client_data["phone"]) == "+7 (999) 123-45-67"
        assert client_data["phone"].normalized == "79991234567"
        assert client_data["email"] == "ivan@example.com"
        assert client_data["telegram_username"] == "ivanov"

    @pytest.mark.asyncio
    async def test_get_client_by_id_not_found(self, client_service: ClientService) -> None:
        """Test getting non-existent client."""
        client_data = await client_service.get_client_by_id(99999)

        assert client_data is None

    @pytest.mark.asyncio
    async def test_get_all_clients(
        self, client_service: ClientService, sample_client: Client, another_client: Client
    ) -> None:
        """Test getting all clients."""
        # Create clients
        await client_service.create_client(sample_client)
        await client_service.create_client(another_client)

        clients = await client_service.get_all_clients()

        assert len(clients) >= 2

        # Check that phones are Phone objects
        for client in clients:
            assert isinstance(client["phone"], Phone)
            assert hasattr(client["phone"], "normalized")
            assert hasattr(client["phone"], "__str__")

    @pytest.mark.asyncio
    async def test_search_clients_by_last_name(
        self, client_service: ClientService, sample_client: Client, another_client: Client
    ) -> None:
        """Test searching clients by last name."""
        # Create clients
        await client_service.create_client(sample_client)
        await client_service.create_client(another_client)

        # Search by last name
        results = await client_service.search_clients("Иванов")

        assert len(results) >= 1
        assert any("Иванов" in client["full_name"] for client in results)

        # Check that phones are Phone objects
        for client in results:
            assert isinstance(client["phone"], Phone)

    @pytest.mark.asyncio
    async def test_search_clients_by_phone(self, client_service: ClientService, sample_client: Client) -> None:
        """Test searching clients by phone number."""
        await client_service.create_client(sample_client)

        # Search by phone (partial)
        results = await client_service.search_clients("999")

        assert len(results) >= 1
        assert any("999" in str(client["phone"]) for client in results)

    @pytest.mark.asyncio
    async def test_search_clients_case_insensitive(self, client_service: ClientService, sample_client: Client) -> None:
        """Test case-insensitive search."""
        await client_service.create_client(sample_client)

        # Search with different cases
        results_lower = await client_service.search_clients("иванов")
        results_upper = await client_service.search_clients("ИВАНОВ")

        assert len(results_lower) == len(results_upper)
        assert len(results_lower) >= 1

    @pytest.mark.asyncio
    async def test_search_clients_no_results(self, client_service: ClientService) -> None:
        """Test search with no results."""
        results = await client_service.search_clients("Несуществующий")

        assert len(results) == 0

    @pytest.mark.asyncio
    async def test_get_client_profile(self, client_service: ClientService, sample_client: Client) -> None:
        """Test getting client profile."""
        client_id = await client_service.create_client(sample_client)

        profile = await client_service.get_client_profile(client_id)

        assert profile is not None
        assert profile.id == client_id
        assert profile.first_name == "Иван"
        assert profile.last_name == "Иванов"
        assert isinstance(profile.phone, Phone)
        assert str(profile.phone) == "+7 (999) 123-45-67"
        assert profile.email == "ivan@example.com"
        assert profile.telegram_username == "ivanov"

    @pytest.mark.asyncio
    async def test_phone_normalization_in_database(self, client_service: ClientService) -> None:
        """Test that phone numbers are stored normalized in database."""
        # Create client with formatted phone
        client = Client(
            first_name="Тест",
            last_name="Тестов",
            phone=Phone("+7 (999) 123-45-67"),
        )

        client_id = await client_service.create_client(client)

        # Get client data and verify phone is normalized
        client_data = await client_service.get_client_by_id(client_id)

        assert client_data is not None
        assert isinstance(client_data, dict)
        assert client_data["phone"].normalized == "79991234567"
        assert str(client_data["phone"]) == "+7 (999) 123-45-67"

    @pytest.mark.asyncio
    async def test_phone_equality(self, client_service: ClientService) -> None:
        """Test phone number equality."""
        phone1 = Phone("+7 (999) 123-45-67")
        phone2 = Phone("79991234567")
        phone3 = Phone("8 999 123 45 67")

        # All should be equal (same normalized value)
        assert phone1 == phone2
        assert phone1 == phone3
        assert phone2 == phone3

        # Different phone
        phone4 = Phone("+7 (888) 555-66-77")
        assert phone1 != phone4
