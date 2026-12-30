import { useEffect, useState } from "react";
import { apiFetch, clearToken, getToken } from "./api";
import { Coin, CoinRing } from "./Coin";
import LoginPage from "./LoginPage";
import ExpensesPage from "./ExpensesPage";
import DashboardPage from "./DashboardPage";
import BudgetsPage from "./BudgetsPage";
import CategoriesPage from "./CategoriesPage";
import AssistantPage from "./AssistantPage";

const PAGES = [
  { id: "dashboard", label: "Dashboard" },
  { id: "assistant", label: "Ask AI" },
  { id: "expenses", label: "Expenses" },
  { id: "budgets", label: "Budgets" },
  { id: "categories", label: "Categories" },
];

const HEADLINE = "Know where every rupee goes.".split(" ");

function AuthScreen({ onLoggedIn }) {
  return (
    <div className="auth">
      <div className="ruler left anim-grow" aria-hidden="true" />
      <div className="ruler right anim-grow" aria-hidden="true" />
      <span className="coord left mono-label anim-fade" style={{ animationDelay: "0.4s" }} aria-hidden="true">₹ INR</span>
      <span className="coord right mono-label anim-fade" style={{ animationDelay: "0.4s" }} aria-hidden="true">v1.0</span>

      <header className="auth-top anim-drop">
        <div className="auth-brand">
          <Coin size={26} /> Expense Tracker
        </div>
      </header>

      <section className="auth-hero">
        <h1 className="auth-headline" aria-label="Know where every rupee goes.">
          {HEADLINE.map((word, i) => (
            <span className="word" key={i} aria-hidden="true">
              <span style={{ animationDelay: `${0.25 + i * 0.08}s` }}>{word}</span>
            </span>
          ))}
        </h1>

        <CoinRing />

        <p className="auth-sub anim-fade" style={{ animationDelay: "1.3s" }}>
          Track spending, set monthly budgets and see clear analytics, all in one place.
        </p>

        <div className="anim-rise" style={{ animationDelay: "1.45s", width: "100%", maxWidth: 400 }}>
          <LoginPage onLoggedIn={onLoggedIn} />
        </div>
      </section>

      <footer className="auth-foot mono-label anim-fade" style={{ animationDelay: "1.6s" }}>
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
          <Coin size={30} />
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
          <span className="user-email" title={user.email}>{user.is_demo ? "Demo account" : user.email}</span>
          <button className="small secondary" onClick={onLogout}>Log out</button>
        </div>
      </aside>

      <main className="content page-enter" key={page}>
        {user.is_demo && (
          <p className="demo-note">
            You're in a private demo with sample data. Change anything you like; it's deleted after a day.
          </p>
        )}
        <h1>{current.label}</h1>
        {page === "dashboard" && <DashboardPage />}
        {page === "assistant" && <AssistantPage />}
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