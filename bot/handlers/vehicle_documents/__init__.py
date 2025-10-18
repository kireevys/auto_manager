"""Vehicle document handlers package."""

from bot.handlers.vehicle_documents.dkp import router as dkp_router
from bot.handlers.vehicle_documents.pts import router as pts_router
from bot.handlers.vehicle_documents.sts import router as sts_router

__all__ = ["pts_router", "sts_router", "dkp_router"]
