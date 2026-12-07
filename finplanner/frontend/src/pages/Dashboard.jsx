import { useEffect, useMemo, useState } from "react";
import { getDashboardData } from "../services/dashboardService";
import AccountsCard from "../components/AccountsCard";
import TransactionsCard from "../components/TransactionsCard";
import ChartCard from "../components/ChartCard";
import QuickAccess from "../components/QuickAccess";
import { errorName, loadName } from "../data/mockData";
import { dashboardHeading, icons } from "../data/mockData";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getDashboardData()
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  const totalBalance = useMemo(() => {
  if (!data) return 0;
  return data.accounts.reduce((sum, a) => sum + a.balance, 0);
}, [data]);

  if (error)
    return (
      <main className="dashboard">
        <p>
          {errorName} {error}
        </p>
      </main>
    );
  if (!data)
    return (
      <main className="dashboard">
        <p>{loadName}</p>
      </main>
    );

  return (
    <main className="dashboard">
      <div className="dashboard-header">
        <h1>{dashboardHeading}</h1>
        {/*<span className="pro-badge">Pro</span>*/}
      </div>
      <div className="cards-row">
        <AccountsCard
          accounts={data.accounts}
          totalBalance={totalBalance}
          title="My accounts"
          totalLabel="Total"
        />
        <TransactionsCard transactions={data.upcomingTransactions} title="Upcoming transactions" />
      </div>
      <div className="cards-row">
        <ChartCard data={data.inflowIncome} title="Inflow & Income" legendNames={["Income", "Expenses"]} />
        <QuickAccess items={data.quickAccess} title="Quick Access"
        icons={icons}/>
      </div>
    </main>
  );
}
