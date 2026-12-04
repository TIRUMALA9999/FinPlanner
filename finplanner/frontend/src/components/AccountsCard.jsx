import Card from "./Card";
import { nameTotal } from "../data/mockData";

export default function AccountsCard({ accounts, totalBalance }) {
  return (
    <Card title="My accounts">
      {accounts.map((a) => (
        <div key={a.id} className="row">
          <span>{a.name}</span>
          <span>€{a.balance.toLocaleString("de-DE")}</span>
        </div>
      ))}
      <div className="row total">
        <span>{nameTotal}</span>
        <span>€{totalBalance.toLocaleString("de-DE")}</span>
      </div>
    </Card>
  );
}