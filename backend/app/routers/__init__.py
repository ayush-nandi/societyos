from app.routers.block import router as block_router
from app.routers.flat import router as flat_router
from app.routers.flat_membership import router as flat_membership_router
from app.routers.society import router as society_router
from app.routers.user import router as user_router
from app.routers.bill import router as bill_router
from app.routers.complaint import router as complaint_router
from app.routers.maintenance_task import router as maintenance_task_router
from app.routers.community import announcement_router, event_router
from app.routers.dashboard import router as dashboard_router

__all__ = [
    "block_router",
    "announcement_router",
    "bill_router",
    "complaint_router",
    "maintenance_task_router",
    "event_router",
    "dashboard_router",
    "flat_membership_router",
    "flat_router",
    "society_router",
    "user_router",
]
