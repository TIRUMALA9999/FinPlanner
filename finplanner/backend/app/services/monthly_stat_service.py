from app.repositories.monthly_stat_repository import list_monthly_stats
from app.schemas.monthly_stat import MonthlyStatOut


from app.schemas.monthly_stat import MonthlyStatOut
from app.services.transaction_service import get_transactions


def get_monthly_stats():
    transactions = get_transactions(page=1, limit=1000)
    stats = {}
    for tx in transactions:
        label = tx.date
        if label not in stats:
            stats[label] = {"label": label, "income": 0, "expenses": 0}
        if tx.amount >= 0:
            stats[label]["income"] += tx.amount
        else:
            stats[label]["expenses"] += -tx.amount
    result = []
    for i, label in enumerate(sorted(stats.keys(), key=lambda l: (int(l.split("/")[2]), int(l.split("/")[1]), int(l.split("/")[0]))), start=1):
        result.append(MonthlyStatOut(id=i, label=label, income=stats[label]["income"], expenses=stats[label]["expenses"]))
    return result