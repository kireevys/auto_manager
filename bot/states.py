"""FSM states for bot handlers."""

from aiogram.fsm.state import State, StatesGroup


class ClientStates(StatesGroup):
    """States for client management."""

    waiting_for_full_name = State()
    waiting_for_email = State()
    waiting_for_telegram = State()
    waiting_for_phone = State()
    confirm_client = State()
    duplicate_phone_action = State()


class ClientSearchStates(StatesGroup):
    """States for client search."""

    waiting_for_search_query = State()


class PassportStates(StatesGroup):
    """States for passport document management."""

    waiting_for_series = State()
    waiting_for_number = State()
    waiting_for_issued_by = State()
    waiting_for_issued_date = State()
    waiting_for_birth_place = State()
    confirm_passport = State()


class DriverLicenseStates(StatesGroup):
    """States for driver license document management."""

    waiting_for_series = State()
    waiting_for_number = State()
    waiting_for_issued_by = State()
    waiting_for_issued_date = State()
    waiting_for_expires_date = State()
    waiting_for_categories = State()
    confirm_license = State()


class VehicleStates(StatesGroup):
    """States for vehicle management."""

    waiting_for_brand = State()
    waiting_for_model = State()
    waiting_for_year = State()
    waiting_for_vin = State()
    waiting_for_license_plate = State()
    waiting_for_purchase_price = State()
    confirm_vehicle = State()


class VehicleSearchStates(StatesGroup):
    """States for vehicle search."""

    waiting_for_search_query = State()


class VehicleDocumentStates(StatesGroup):
    """States for vehicle document management."""

    # PTS states
    waiting_for_pts_series = State()
    waiting_for_pts_number = State()
    waiting_for_pts_issued_by = State()
    waiting_for_pts_issued_date = State()
    waiting_for_pts_vehicle_mark = State()
    waiting_for_pts_vehicle_model = State()
    waiting_for_pts_year = State()
    waiting_for_pts_vin = State()
    waiting_for_pts_engine_number = State()
    waiting_for_pts_body_number = State()
    waiting_for_pts_color = State()
    confirm_pts = State()

    # STS states
    waiting_for_sts_series = State()
    waiting_for_sts_number = State()
    waiting_for_sts_issued_by = State()
    waiting_for_sts_issued_date = State()
    waiting_for_sts_registration_date = State()
    waiting_for_sts_vehicle_mark = State()
    waiting_for_sts_vehicle_model = State()
    waiting_for_sts_year = State()
    waiting_for_sts_vin = State()
    waiting_for_sts_license_plate = State()
    waiting_for_sts_owner_name = State()
    waiting_for_sts_owner_address = State()
    waiting_for_sts_engine_number = State()
    waiting_for_sts_body_number = State()
    waiting_for_sts_color = State()
    confirm_sts = State()

    # DKP states
    waiting_for_dkp_number = State()
    waiting_for_dkp_seller_name = State()
    confirm_dkp = State()


class ContractStates(StatesGroup):
    """States for contract management."""

    waiting_for_client_selection = State()
    waiting_for_client_search = State()
    waiting_for_vehicle_selection = State()
    waiting_for_vehicle_search = State()
    waiting_for_monthly_payment = State()
    waiting_for_payment_day = State()
    waiting_for_buyout_amount = State()
    confirm_contract = State()


class PaymentStates(StatesGroup):
    """States for payment management."""

    waiting_for_contract_selection = State()
    waiting_for_amount = State()
    waiting_for_payment_type = State()
    waiting_for_date = State()
    confirm_payment = State()


class DocumentStates(StatesGroup):
    """States for document management."""

    waiting_for_document_type = State()
    waiting_for_file_upload = State()
    waiting_for_contract_selection = State()
    confirm_document = State()
