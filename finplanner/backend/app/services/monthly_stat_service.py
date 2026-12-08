from app.repositories.monthly_stat_repository import list_monthly_stats
from app.schemas.monthly_stat import MonthlyStatOut


def get_monthly_stats():
    stats = list_monthly_stats()
    return [MonthlyStatOut(**s) for s in stats]