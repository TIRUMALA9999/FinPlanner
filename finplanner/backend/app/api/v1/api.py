from fastapi import APIRouter, Depends

from app.api.v1.endpoints import (
    accounts,
    agent,
    auth,
    chat,
    dashboard,
    health,
    monthly_stats,
    transactions,
)
from app.services.auth_service import get_current_user

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(
    accounts.router,
    dependencies=[Depends(get_current_user)],
)
api_router.include_router(
    dashboard.router,
    dependencies=[Depends(get_current_user)],
)
api_router.include_router(
    transactions.router,
    dependencies=[Depends(get_current_user)],
)
api_router.include_router(
    monthly_stats.router,
    dependencies=[Depends(get_current_user)],
)
api_router.include_router(
    chat.router,
    dependencies=[Depends(get_current_user)],
)
api_router.include_router(
    agent.router,
    dependencies=[Depends(get_current_user)],
)