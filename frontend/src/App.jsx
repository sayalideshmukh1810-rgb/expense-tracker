import { useEffect, useState } from "react";
import { apiFetch, clearToken, getToken } from "./api";
import LoginPage from "./LoginPage";
import ExpensesPage from "./ExpensesPage";
import DashboardPage from "./DashboardPage";
import BudgetsPage from "./BudgetsPage";
import CategoriesPage from "./CategoriesPage";

const TABS = [
  { id: "dashboard", label: "Dashboard" },
  { id: "expenses", label: "Expenses" },
  { id: "budgets", label: "Budgets" },
  { id: "categories", label: "Categories" },
];

function Home({ onLogout }) {
  const [user, setUser] = useState(null);
  const [tab, setTab] = useState("dashboard");

  useEffect(() => {
    apiFetch("/auth/me")
      .then(setUser)
      .catch(() => onLogout());
  }, [onLogout]);

  if (!user) return <p className="card">Loading...</p>;

  return (
    <div className="page">
      <header className="topbar">
        <span>Logged in as <strong>{user.email}</strong></span>
        <button className="small" onClick={onLogout}>Log out</button>
      </header>
      <nav className="tabs">
        {TABS.map((t) => (
          <button
            key={t.id}
            className={tab === t.id ? "tab active" : "tab"}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </nav>
      {tab === "dashboard" && <DashboardPage />}
      {tab === "expenses" && <ExpensesPage />}
      {tab === "budgets" && <BudgetsPage />}
      {tab === "categories" && <CategoriesPage />}
    </div>
  );
}

export default function App() {
  const [loggedIn, setLoggedIn] = useState(Boolean(getToken()));

  function handleLogout() {
    clearToken();
    setLoggedIn(false);
  }

  if (!loggedIn) {
    return <LoginPage onLoggedIn={() => setLoggedIn(true)} />;
  }
  return <Home onLogout={handleLogout} />;
}