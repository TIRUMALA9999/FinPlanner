import Tag from "./Tag";
import { formatCurrency } from "../utils/formatCurrency";

export default function TransactionRow({ txn }) {
  return (
    <div className="row txn-row">
      <span>{txn.date}</span>
      <span className={txn.amount >= 0 ? "positive" : "negative"}>
        {txn.amount >= 0 ? "+" : ""}
        {formatCurrency(txn.amount)}
      </span>
      <span>{txn.name}</span>
      <Tag>{txn.tag}</Tag>
    </div>
  );
}
