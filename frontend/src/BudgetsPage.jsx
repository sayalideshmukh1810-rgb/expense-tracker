import { useEffect, useState } from "react";
import { apiFetch } from "./api";
import { currentMonth, money } from "./format";

export default function BudgetsPage() {
  const month = currentMonth();
  const [categories, setCategories] = useState([]);
  const [statuses, setStatuses] = useState([]);
  const [categoryId, setCategoryId] = useState("");
  const [limit, setLimit] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function loadStatuses() {
    setStatuses(await apiFetch(`/analytics/budget-status?month=${month}`));
  }

  useEffect(() => {
    Promise.all([apiFetch("/categories"), apiFetch(`/analytics/budget-status?month=${month}`)])
      .then(([cats, sts]) => {
        setCategories(cats);
        setCategoryId(cats[0]?.id ?? "");
        setStatuses(sts);
      })
      .catch((err) => setError(err.message));
  }, [month]);

  function startEdit(status) {
    setCategoryId(status.category_id);
    setLimit(status.limit_amount);
    setError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function handleSet(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      await apiFetch("/budgets", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          category_id: Number(categoryId),
          month,
          limit_amount: limit,
        }),
      });
      setLimit("");
      await loadStatuses();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(budgetId) {
    if (!window.confirm("Remove this budget?")) return;
    try {
      await apiFetch(`/budgets/${budgetId}`, { method: "DELETE" });
      await loadStatuses();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <>
      <div className="card">
        <h2>Set a budget for {month}</h2>
        <form onSubmit={handleSet}>
          <div className="row">
            <label>
              Category
              <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </label>
            <label>
              Monthly limit (₹)
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={limit}
                onChange={(e) => setLimit(e.target.value)}
                required
              />
            </label>
          </div>
          {error && <p className="error">{error}</p>}
          <button type="submit" disabled={saving}>
            {saving ? "Saving..." : "Save budget"}
          </button>
        </form>
        <p className="muted">Setting a budget for a category that already has one updates it.</p>
      </div>

      <div className="card">
        <h2>This month's budgets</h2>
        {statuses.length === 0 ? (
          <p className="muted">No budgets yet. Set one above.</p>
        ) : (
          statuses.map((s) => (
            <div key={s.budget_id} className="budget-item">
              <div className="budget-head">
                <strong>{s.name}</strong>
                <div className="row-right">
                  <span className="muted">
                    {money(s.spent)} of {money(s.limit_amount)}
                  </span>
                  <button className="icon" onClick={() => startEdit(s)} aria-label="Edit budget">
                    ✎
                  </button>
                  <button className="icon" onClick={() => handleDelete(s.budget_id)} aria-label="Remove budget">
                    ✕
                  </button>
                </div>
              </div>
              <div className="bar">
                <div
                  className={`fill ${s.status}`}
                  style={{ width: `${Math.min(s.percent_used, 100)}%` }}
                />
              </div>
              <div className={`budget-note ${s.status}`}>
                {s.percent_used}% used ·{" "}
                {Number(s.remaining) >= 0
                  ? `${money(s.remaining)} left`
                  : `${money(-Number(s.remaining))} over!`}
              </div>
            </div>
          ))
        )}
      </div>
    </>
  );
}