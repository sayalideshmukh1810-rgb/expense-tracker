import { useEffect, useState } from "react";
import { apiFetch, clearToken, getToken } from "./api";
import { Coin, CoinRing } from "./Coin";
import LoginPage from "./LoginPage";
import ExpensesPage from "./ExpensesPage";
import DashboardPage from "./DashboardPage";
import BudgetsPage from "./BudgetsPage";
import CategoriesPage from "./CategoriesPage";

const PAGES = [
  { id: "dashboard", label: "Dashboard" },
  { id: "expenses", label: "Expenses" },
  { id: "budgets", label: "Budgets" },
  { id: "categories", label: "Categories" },
];

function AuthScreen({ onLoggedIn }) {
  return (
    <div className="auth">
      <div className="ruler left" aria-hidden="true" />
      <div className="ruler right" aria-hidden="true" />
      <span className="coord left mono-label" aria-hidden="true">₹ INR</span>
      <span className="coord right mono-label" aria-hidden="true">v1.0</span>

      <header className="auth-top">
        <div className="auth-brand">
          <Coin symbol="₹" size={26} /> Expense Tracker
        </div>
      </header>

      <section className="auth-hero">
        <span className="mono-label"><span className="dot" />Expense intelligence</span>
        <h1 className="auth-headline">Know where every rupee goes.</h1>
        <CoinRing />
        <p className="auth-sub">
          Track spending, set monthly budgets and see clear analytics, all in one place.
        </p>
        <LoginPage onLoggedIn={onLoggedIn} />
      </section>

        <footer className="auth-foot mono-label">
        Coin image: The Metropolitan Museum of Art, Open Access
      </footer>
    </div>
  );
}

function Home({ onLogout }) {
  const [user, setUser] = useState(null);
  const [page, setPage] = useState("dashboard");

  useEffect(() => {
    apiFetch("/auth/me")
      .then(setUser)
      .catch(() => onLogout());
  }, [onLogout]);

  if (!user) {
    return (
      <div className="auth" style={{ justifyContent: "center", alignItems: "center" }}>
        <span className="mono-label">Loading…</span>
      </div>
    );
  }

  const current = PAGES.find((p) => p.id === page);

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <Coin symbol="₹" size={30} />
          <span>Expense Tracker</span>
        </div>
        <nav className="nav">
          {PAGES.map((p) => (
            <button
              key={p.id}
              className={page === p.id ? "nav-item active" : "nav-item"}
              onClick={() => setPage(p.id)}
            >
              {p.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <span className="user-email" title={user.email}>{user.email}</span>
          <button className="small secondary" onClick={onLogout}>Log out</button>
        </div>
      </aside>

      <main className="content page-enter" key={page}>
        <h1>{current.label}</h1>
        {page === "dashboard" && <DashboardPage />}
        {page === "expenses" && <ExpensesPage />}
        {page === "budgets" && <BudgetsPage />}
        {page === "categories" && <CategoriesPage />}
      </main>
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
    return <AuthScreen onLoggedIn={() => setLoggedIn(true)} />;
  }
  return <Home onLogout={handleLogout} />;
}