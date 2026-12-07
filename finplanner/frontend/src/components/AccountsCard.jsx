import Card from "./Card";
import { nameTotal } from "../data/mockData";
import { formatCurrency } from "../utils/formatCurrency";

export default function AccountsCard({ accounts, totalBalance }) {
  return (
    <Card title="My accounts">
      {accounts.map((a) => (
        <div key={a.id} className="row">
          <span>{a.name}</span>
          <span>{formatCurrency(a.balance)}</span>
        </div>
      ))}
      <div className="row total">
        <span>{nameTotal}</span>
        <span>{formatCurrency(totalBalance)}</span>
      </div>
    </Card>
  );
}
