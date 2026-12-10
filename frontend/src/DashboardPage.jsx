import { useEffect, useState } from "react";
import {
  Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { apiFetch } from "./api";

const COLORS = ["#780116", "#F7B538", "#A8323F", "#E39A1E", "#C9606B", "#FAD27A", "#4E0010"];

function money(amount) {
  return "₹" + Number(amount).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export default function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [byCategory, setByCategory] = useState(null);
  const [trend, setTrend] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiFetch("/analytics/summary"),
      apiFetch("/analytics/by-category"),
      apiFetch("/analytics/trend?months=6"),
    ])
      .then(([s, c, t]) => {
        setSummary(s);
        setByCategory(c);
        setTrend(t.map((m) => ({ month: m.month, total: Number(m.total) })));
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <div className="card"><p className="error">{error}</p></div>;
  if (!summary || !byCategory) return <p className="card">Loading...</p>;

  const pieData = byCategory.categories.map((c) => ({ name: c.name, value: Number(c.total) }));
  const change = summary.change_percent;

  return (
    <>
      <div className="card">
        <h2>This month</h2>
        <div className="big-number">{money(summary.total)}</div>
        <p className="muted">
          {summary.expense_count} expenses ·{" "}
          {change === null ? (
            "no spending last month to compare"
          ) : (
            <span className={change > 0 ? "up" : "down"}>
              {change > 0 ? "▲" : "▼"} {Math.abs(change)}% vs last month
            </span>
          )}
        </p>
      </div>

      <div className="card">
        <h2>Spending by category</h2>
        {pieData.length === 0 ? (
          <p className="muted">No spending this month yet.</p>
        ) : (
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie
                data={pieData}
                dataKey="value"
                nameKey="name"
                innerRadius={60}
                outerRadius={100}
                label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
              >
                {pieData.map((entry, i) => (
                  <Cell key={entry.name} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip formatter={(value) => money(value)} />
            </PieChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="card">
        <h2>Last 6 months</h2>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={trend}>
            <XAxis dataKey="month" fontSize={12} />
            <YAxis fontSize={12} />
            <Tooltip formatter={(value) => money(value)} />
            <Bar dataKey="total" fill="#780116" radius={[10, 10, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </>
  );
}