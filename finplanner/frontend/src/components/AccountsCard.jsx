import Card from "./Card";
import { formatCurrency } from "../utils/formatCurrency";

export default function AccountsCard({ accounts, totalBalance, title, totalLabel }) {
  return (
    <Card title={title}>
      {accounts.map((a) => (
        <div key={a.id} className="row">
          <span>{a.name}</span>
          <span>{formatCurrency(a.balance)}</span>
        </div>
      ))}
      <div className="row total">
        <span>{totalLabel}</span>
        <span>{formatCurrency(totalBalance)}</span>
      </div>
    </Card>
  );
}
