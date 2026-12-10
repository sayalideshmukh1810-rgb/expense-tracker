import { useEffect, useState } from "react";
import { apiFetch } from "./api";
import { money, today } from "./format";

export default function ExpensesPage() {
  const [categories, setCategories] = useState([]);
  const [expenses, setExpenses] = useState([]);
  const [total, setTotal] = useState(0);

  const [editingId, setEditingId] = useState(null);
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

  function resetForm() {
    setEditingId(null);
    setAmount("");
    setSpentOn(today());
    setNote("");
    setError("");
  }

  function startEdit(expense) {
    setEditingId(expense.id);
    setAmount(expense.amount);
    setCategoryId(expense.category.id);
    setSpentOn(expense.spent_on);
    setNote(expense.note ?? "");
    setError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    const body = JSON.stringify({
      amount,
      category_id: Number(categoryId),
      spent_on: spentOn,
      note: note || null,
    });
    try {
      if (editingId) {
        await apiFetch(`/expenses/${editingId}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body,
        });
      } else {
        await apiFetch("/expenses", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body,
        });
      }
      resetForm();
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
      if (id === editingId) resetForm();
      await loadExpenses();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <>
      <div className="card">
        <h2>{editingId ? "Edit expense" : "Add expense"}</h2>
        <form onSubmit={handleSubmit}>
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
            {saving ? "Saving..." : editingId ? "Save changes" : "Add expense"}
          </button>
          {editingId && (
            <button type="button" className="secondary" onClick={resetForm}>
              Cancel
            </button>
          )}
        </form>
      </div>

      <div className="card">
        <h2>Recent expenses <span className="muted">({total} total)</span></h2>
        {expenses.length === 0 ? (
          <p className="muted">No expenses yet. Add your first one above.</p>
        ) : (
          <ul className="expense-list">
            {expenses.map((e) => (
              <li key={e.id} className={e.id === editingId ? "editing" : ""}>
                <div>
                  <strong>{e.category.name}</strong>
                  <div className="muted">
                    {e.spent_on}
                    {e.note ? ` · ${e.note}` : ""}
                  </div>
                </div>
                <div className="row-right">
                  <span>{money(e.amount)}</span>
                  <button className="icon" onClick={() => startEdit(e)} aria-label="Edit expense">
                    ✎
                  </button>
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