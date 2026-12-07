import { useEffect, useState } from "react";
import { getDashboardData } from "../services/dashboardService";
import AccountsCard from "../components/AccountsCard";
import TransactionsCard from "../components/TransactionsCard";
import ChartCard from "../components/ChartCard";
import QuickAccess from "../components/QuickAccess";
import { dashboardHeading } from "../data/mockData";
import { errorName, loadName } from "../data/mockData";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getDashboardData()
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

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
          totalBalance={data.totalBalance}
        />
        <TransactionsCard transactions={data.upcomingTransactions} />
      </div>
      <div className="cards-row">
        <ChartCard data={data.inflowIncome} />
        <QuickAccess items={data.quickAccess} />
      </div>
    </main>
  );
}
