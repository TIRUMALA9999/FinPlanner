from fastapi import APIRouter

from app.services.monthly_stat_service import get_monthly_stats

router = APIRouter()


@router.get("/api/monthly-stats")
def list_monthly_stats():
    return get_monthly_stats()