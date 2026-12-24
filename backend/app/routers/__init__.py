from app.routers.block import router as block_router
from app.routers.flat import router as flat_router
from app.routers.flat_membership import router as flat_membership_router
from app.routers.society import router as society_router
from app.routers.user import router as user_router

__all__ = [
    "block_router",
    "flat_membership_router",
    "flat_router",
    "society_router",
    "user_router",
]
