import Tag from "./Tag";

export default function TransactionRow({ txn }) {
  const tagName = txn.tag === "Supplier"
  return (
    <div className="row txn-row">
      <span>{txn.date}</span>
      <span className={txn.amount.startsWith("+") ? "positive" : "negative"}>
        {txn.amount}
      </span>
      <span>{txn.name}</span>
      <Tag className={tagName ? "" : "edit-tag"}>{txn.tag}</Tag>
    </div>
  );
}