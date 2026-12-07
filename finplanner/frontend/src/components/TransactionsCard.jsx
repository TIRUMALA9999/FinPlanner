import Card from "./Card";
import TransactionRow from "./TransactionRow";

export default function TransactionsCard({ transactions }) {
  return (
    <Card title="Upcoming transactions">
      {transactions.map((t) => (
        <TransactionRow key={t.id} txn={t} />
      ))}
    </Card>
  );
}
