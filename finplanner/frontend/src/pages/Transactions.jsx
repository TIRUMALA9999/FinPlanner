import { useEffect, useState } from "react";
import { FiPlus, FiTrash2, FiX } from "react-icons/fi";
import { getTransactions, createTransaction, deleteTransaction } from "../services/transactionService";
import { formatCurrency } from "../utils/formatCurrency";
import { useDashboard } from "../context/DashboardContext";

// Calendar "2026-12-16" -> previous format "16/12/26"
function todayISO() {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

function toDisplayDate(isoDate) {
  const [y, m, d] = isoDate.split("-");
  return `${d}/${m}/${y.slice(2)}`;
}

export default function Transactions() {
  const { refreshDashboard } = useDashboard();
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [date, setDate] = useState(todayISO);
  const [amount, setAmount] = useState("");
  const [name, setName] = useState("");
  const [tag, setTag] = useState("");
  const [formError, setFormError] = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [search, setSearch] = useState("");
  const [sortKey, setSortKey] = useState(null);
  const [sortDir, setSortDir] = useState(1);
  const [toast, setToast] = useState("");

  async function load() {
    try {
      const data = await getTransactions(1, 100);
      setTransactions(data);
    } catch {
      setError("Transactions load avvaledhu");
    } finally {
      setLoading(false);
    }
  }

  // eslint-disable-next-line react-hooks/set-state-in-effect -- data fetch on mount
  useEffect(() => { void load(); }, []);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(""), 3000);
    return () => clearTimeout(t);
  }, [toast]);
  useEffect(() => {
    function onKey(e) { if (e.key === "Escape") setShowModal(false); }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    try {
      await createTransaction({
        date: toDisplayDate(date),
        amount: Number(amount),
        name,
        tag,
        accountId: 1,
      });
      await load();
      await refreshDashboard();
      setDate(todayISO()); setAmount(""); setName(""); setTag("");
      setFormError(null);
      setShowModal(false);
      setToast("✅ Transaction added");
    } catch {
      setFormError("Transaction save avvaledhu");
    } finally {
      setSaving(false);
    }
  }

  async function handleDeleteRow(tx) {
    if (!window.confirm(`Delete "${tx.name}" (${formatCurrency(tx.amount)})?`)) return;
    setDeletingId(tx.id);
    setTransactions((prev) => prev.filter((t) => t.id !== tx.id));
    try {
      await deleteTransaction(Number(tx.id));
      await load();
      await refreshDashboard();
      setToast("🗑️ Transaction deleted");
    } catch {
      await load();
      await refreshDashboard();
      setToast("❌ Transaction delete avvaledhu");
    } finally {
      setDeletingId(null);
    }
  }

  function toggleSort(key) {
    if (sortKey === key) setSortDir(-sortDir);
    else { setSortKey(key); setSortDir(1); }
  }
  const arrow = (key) => (sortKey === key ? (sortDir === 1 ? " ↑" : " ↓") : "");

  const visible = transactions
    .filter((tx) =>
      [tx.date, tx.name, tx.tag].join(" ").toLowerCase().includes(search.toLowerCase())
    )
    .sort((a, b) => {
      if (!sortKey) return 0;
      const x = a[sortKey], y = b[sortKey];
      return (typeof x === "number" ? x - y : String(x).localeCompare(String(y))) * sortDir;
    });

  return (
    <div className="transactions-page">
      <div className="page-header">
        <div>
          <h1>Transactions</h1>
          <p className="page-subtitle">{transactions.length} transactions · click a header to sort</p>
        </div>
        <button className="btn-primary" onClick={() => setShowModal(true)}>
          <FiPlus /> Add Transaction
        </button>
      </div>

      <div className="table-card">
        <div className="table-toolbar">
          <input className="table-search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="🔍 Search date, company, tag..." />
          <span className="page-subtitle">{visible.length} shown</span>
        </div>
        {loading ? (
          <div className="skeleton"><div /><div /><div /><div /></div>
        ) : error ? (
          <div className="empty-state"><p className="empty-title">Could not load transactions</p><p>{error}</p></div>
        ) : visible.length === 0 ? (
          <div className="empty-state">
            <p className="empty-title">No transactions found</p>
            <p>Add your first transaction to get started.</p>
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th className="sortable" onClick={() => toggleSort("date")}>Date{arrow("date")}</th>
                  <th className="sortable" onClick={() => toggleSort("name")}>Company{arrow("name")}</th>
                  <th className="sortable" onClick={() => toggleSort("tag")}>Tag{arrow("tag")}</th>
                  <th className="num sortable" onClick={() => toggleSort("amount")}>Amount{arrow("amount")}</th>
                  <th className="actions">Actions</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((tx) => (
                  <tr key={tx.id}>
                    <td>{tx.date}</td>
                    <td><strong>{tx.name}</strong></td>
                    <td><span className="tag">{tx.tag}</span></td>
                    <td className={`num ${tx.amount >= 0 ? "positive" : "negative"}`}>{formatCurrency(tx.amount)}</td>
                    <td className="actions">
                      <button className="icon-btn danger" title="Delete transaction" aria-label={`Delete ${tx.name}`} disabled={deletingId === tx.id} onClick={() => handleDeleteRow(tx)}>
                        <FiTrash2 />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showModal && (
        <div className="modal-backdrop">
          <form className="modal" onSubmit={handleSubmit}>
            <div className="page-header">
              <h2>Add Transaction</h2>
              <button type="button" className="icon-btn" title="Close" onClick={() => setShowModal(false)}><FiX /></button>
            </div>
            <div className="field">
              <label htmlFor="tx-date">Date</label>
              <input id="tx-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} required />
            </div>
            <div className="field">
              <label htmlFor="tx-amount">Amount (€)</label>
              <input id="tx-amount" value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="e.g. 250 or -90" type="number" required />
            </div>
            <div className="field">
              <label htmlFor="tx-name">Company Name</label>
              <input id="tx-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Company Name" required />
            </div>
            <div className="field">
              <label htmlFor="tx-tag">Tag</label>
              <input id="tx-tag" value={tag} onChange={(e) => setTag(e.target.value)} placeholder="e.g. Stocks, Supplier, Subscription" required />
            </div>
            {formError && <p className="form-error">{formError}</p>}
            <div className="modal-actions">
              <button type="button" className="btn-ghost" onClick={() => setShowModal(false)}>Cancel</button>
              <button type="submit" className="btn-primary" disabled={saving}>{saving ? "Saving..." : "Add Transaction"}</button>
            </div>
          </form>
        </div>
      )}
      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}