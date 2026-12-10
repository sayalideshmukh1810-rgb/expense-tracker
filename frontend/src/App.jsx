import { useEffect, useState } from "react";
import { apiFetch, clearToken, getToken } from "./api";
import LoginPage from "./LoginPage";
import ExpensesPage from "./ExpensesPage";

function Home({ onLogout }) {
  const [user, setUser] = useState(null);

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
      <ExpensesPage />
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
