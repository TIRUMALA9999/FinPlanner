from app.schemas.dashboard import DashboardOut
from app.services.account_service import get_accounts
from app.services.monthly_stat_service import get_monthly_stats
from app.services.transaction_service import get_transactions

QUICK_ACCESS = ["Account", "Projects", "Forecast", "Money & Cashflow"]


def get_dashboard():
    accounts = get_accounts(page=1, limit=1000)
    transactions = get_transactions(page=1, limit=1000)
    stats = get_monthly_stats()
    total = sum(acc.balance for acc in accounts)
    return DashboardOut(
        heading="Welcome!",
        accounts=accounts,
        totalBalance=total,
        upcomingTransactions=transactions,
        inflowIncome=stats,
        quickAccess=QUICK_ACCESS,
    )