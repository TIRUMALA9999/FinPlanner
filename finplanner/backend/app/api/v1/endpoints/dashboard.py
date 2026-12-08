from fastapi import APIRouter

from app.services.dashboard_service import get_dashboard

router = APIRouter()


@router.get("/api/dashboard")
def get_dashboard_endpoint():
    return get_dashboard()