from fastapi import APIRouter

from app.api.v1.endpoints import accounts, dashboard, health, monthly_stats, transactions

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(accounts.router)
api_router.include_router(dashboard.router)
api_router.include_router(transactions.router)
api_router.include_router(monthly_stats.router)