import { useEffect, useState } from "react";
import { getTransactions, createTransaction, deleteTransaction } from "../services/transactionService";
import { formatCurrency } from "../utils/formatCurrency";

export default function Transactions() {
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [date, setDate] = useState("");
  const [amount, setAmount] = useState("");
  const [name, setName] = useState("");
  const [tag, setTag] = useState("");
  const [formError, setFormError] = useState(null);
  const [deleteId, setDeleteId] = useState("");
  const [deleteError, setDeleteError] = useState(null);

  async function load() {
    try {
      const data = await getTransactions(1, 100);
      setTransactions(data);
    } catch (err) {
      setError("Transactions load avvaledhu");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    try {
      await createTransaction({
        date,
        amount: Number(amount),
        name,
        tag,
        accountId: 1,
      });
      await load();
      setDate("");
      setAmount("");
      setName("");
      setTag("");
      setFormError(null);
    } catch (err) {
      setFormError("Transaction save avvaledhu");
    }
  }

  async function handleDelete(e) {
  e.preventDefault();
  try {
    await deleteTransaction(Number(deleteId));
    await load();
    setDeleteId("");
    setDeleteError(null);
  } catch (err) {
    setDeleteError("Transaction delete avvaledhu — ID correct na check cheyyi");
  }
}

  if (loading) return <p>Loading...</p>;
  if (error) return <p>{error}</p>;

  return (
    <div className="transactions-page">
      <h1>Transactions</h1>
      <form onSubmit={handleSubmit}>
        <input value={date} onChange={(e) => setDate(e.target.value)} placeholder="Date (dd/mm/yy)" />
        <input value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="Amount" type="number" />
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Company Name" />
        <input value={tag} onChange={(e) => setTag(e.target.value)} placeholder="Tag" />
        <button type="submit">Add Transaction</button>
      </form>
      {formError && <p>{formError}</p>}
      <ul>
        {transactions.map((tx) => (
          <li key={tx.id}>
            <span>{tx.date}</span>
            <span>{tx.name}</span>
            <span>{tx.tag}</span>
            <span>{formatCurrency(tx.amount)}</span>
          </li>
        ))}
      </ul>
        <h2>Delete Transaction</h2>
    <form onSubmit={handleDelete}>
    <input value={deleteId} onChange={(e) => setDeleteId(e.target.value)} placeholder="Transaction ID" type="number" />
    <button type="submit">Delete Transaction</button>
    </form>
    {deleteError && <p>{deleteError}</p>}
    </div>
  );
}