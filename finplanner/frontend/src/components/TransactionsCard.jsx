import Card from "./Card";
import TransactionRow from "./TransactionRow";

export default function TransactionsCard({ transactions ,title}) {
  return (
    <Card title={title}>
      {transactions.map((t) => (
        <TransactionRow key={t.id} txn={t} />
      ))}
    </Card>
  );
}
