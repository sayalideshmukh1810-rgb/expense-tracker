import { useEffect, useState } from "react";
import { apiFetch } from "./api";

function today() {
  return new Date().toLocaleDateString("en-CA"); // "YYYY-MM-DD" in local time
}

function formatMoney(amount) {
  return "₹" + Number(amount).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export default function ExpensesPage() {
  const [categories, setCategories] = useState([]);
  const [expenses, setExpenses] = useState([]);
  const [total, setTotal] = useState(0);

  const [amount, setAmount] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [spentOn, setSpentOn] = useState(today());
  const [note, setNote] = useState("");

  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function loadExpenses() {
    const page = await apiFetch("/expenses?limit=20");
    setExpenses(page.items);
    setTotal(page.total);
  }

  useEffect(() => {
    Promise.all([apiFetch("/categories"), apiFetch("/expenses?limit=20")])
      .then(([cats, page]) => {
        setCategories(cats);
        setCategoryId(cats[0]?.id ?? "");
        setExpenses(page.items);
        setTotal(page.total);
      })
      .catch((err) => setError(err.message));
  }, []);

  async function handleAdd(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      await apiFetch("/expenses", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          amount,
          category_id: Number(categoryId),
          spent_on: spentOn,
          note: note || null,
        }),
      });
      setAmount("");
      setNote("");
      await loadExpenses();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm("Delete this expense?")) return;
    try {
      await apiFetch(`/expenses/${id}`, { method: "DELETE" });
      await loadExpenses();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <>
      <div className="card">
        <h2>Add expense</h2>
        <form onSubmit={handleAdd}>
          <div className="row">
            <label>
              Amount (₹)
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                required
              />
            </label>
            <label>
              Category
              <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </label>
          </div>
          <div className="row">
            <label>
              Date
              <input
                type="date"
                value={spentOn}
                max={today()}
                onChange={(e) => setSpentOn(e.target.value)}
                required
              />
            </label>
            <label>
              Note (optional)
              <input value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} />
            </label>
          </div>
          {error && <p className="error">{error}</p>}
          <button type="submit" disabled={saving}>
            {saving ? "Saving..." : "Add expense"}
          </button>
        </form>
      </div>

      <div className="card">
        <h2>Recent expenses <span className="muted">({total} total)</span></h2>
        {expenses.length === 0 ? (
          <p className="muted">No expenses yet. Add your first one above.</p>
        ) : (
          <ul className="expense-list">
            {expenses.map((e) => (
              <li key={e.id}>
                <div>
                  <strong>{e.category.name}</strong>
                  <div className="muted">
                    {e.spent_on}
                    {e.note ? ` · ${e.note}` : ""}
                  </div>
                </div>
                <div className="row-right">
                  <span>{formatMoney(e.amount)}</span>
                  <button className="icon" onClick={() => handleDelete(e.id)} aria-label="Delete expense">
                    ✕
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}