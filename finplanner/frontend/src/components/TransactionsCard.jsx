import Card from "./Card";
import TransactionRow from "./TransactionRow";

export default function TransactionsCard({ title, transactions }) {
  return (
    <Card title={title}>
      <div className="row txn-row txn-head">
        <span>Date</span>
        <span>Amount</span>
        <span>Company</span>
        <span>Tag</span>
      </div>
      <div className="transactions-list">
        {transactions.map((t) => (
          <TransactionRow key={t.id} txn={t} />
        ))}
      </div>
    </Card>
  );
}