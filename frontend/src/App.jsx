import { useEffect, useState } from "react";
import { apiFetch, clearToken, getToken } from "./api";
import LoginPage from "./LoginPage";
import ExpensesPage from "./ExpensesPage";
import DashboardPage from "./DashboardPage";
import BudgetsPage from "./BudgetsPage";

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
        <button
          className={tab === "dashboard" ? "tab active" : "tab"}
          onClick={() => setTab("dashboard")}
        >
          Dashboard
        </button>
        <button
          className={tab === "expenses" ? "tab active" : "tab"}
          onClick={() => setTab("expenses")}
        >
          Expenses
        </button>
        <button
          className={tab === "budgets" ? "tab active" : "tab"}
          onClick={() => setTab("budgets")}
        >
          Budgets
        </button>
      </nav>
      {tab === "dashboard" && <DashboardPage />}
      {tab === "expenses" && <ExpensesPage />}
      {tab === "budgets" && <BudgetsPage />}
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