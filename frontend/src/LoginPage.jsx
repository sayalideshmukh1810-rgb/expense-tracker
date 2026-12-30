import { useState } from "react";
import { login, register, resendCode, startDemo, verifyEmail } from "./api";

export default function LoginPage({ onLoggedIn }) {
  const [mode, setMode] = useState("login"); // "login" | "register" | "verify"
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  function goTo(newMode) {
    setMode(newMode);
    setError("");
    setInfo("");
    setCode("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "verify") {
        await verifyEmail(email, code);
        onLoggedIn();
      } else if (mode === "register") {
        await register(email, password);
        goTo("verify");
        setInfo(`We sent a 6-digit code to ${email}. Check your spam folder too.`);
      } else {
        await login(email, password);
        onLoggedIn();
      }
    } catch (err) {
      if (mode === "login" && err.status === 403) {
        goTo("verify");
        setInfo("Your email isn't verified yet. Enter the code we sent, or ask for a new one.");
      } else {
        setError(err.message);
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleDemo() {
    setError("");
    setDemoLoading(true);
    // The free server sleeps when idle, so explain the wait if it's a cold start.
    const slow = setTimeout(
      () => setInfo("Waking up the server. The first visit can take about a minute."),
      3000,
    );
    try {
      await startDemo();
      onLoggedIn();
    } catch (err) {
      setInfo("");
      setError(err.message);
      setDemoLoading(false);
    } finally {
      clearTimeout(slow);
    }
  }

  async function handleResend() {
    setError("");
    try {
      await resendCode(email);
      setInfo("If your account needs verifying, a new code is on its way. You can ask once a minute.");
    } catch (err) {
      setError(err.message);
    }
  }

  const titles = { login: "Log in", register: "Create account", verify: "Verify your email" };
  const buttons = { login: "Log in", register: "Sign up", verify: "Verify" };

  return (
    <div className="card">
      <h1>{titles[mode]}</h1>
      <form onSubmit={handleSubmit}>
        {mode !== "verify" && (
          <>
            <label>
              Email
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </label>
            <label>
              Password
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
            </label>
          </>
        )}

        {mode === "verify" && (
          <label>
            6-digit code
            <input
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
              inputMode="numeric"
              autoComplete="one-time-code"
              maxLength={6}
              placeholder="123456"
              required
            />
          </label>
        )}

        {info && <p className="info">{info}</p>}
        {error && <p className="error">{error}</p>}

        <button type="submit" disabled={loading || demoLoading || (mode === "verify" && code.length !== 6)}>
          {loading ? "Please wait..." : buttons[mode]}
        </button>
      </form>

      {mode === "login" && (
        <button type="button" className="demo-button" onClick={handleDemo} disabled={loading || demoLoading}>
          {demoLoading ? "Opening demo..." : "Try the demo, no sign-up"}
        </button>
      )}

      {mode === "verify" ? (
        <>
          <button className="link" onClick={handleResend}>Send a new code</button>
          <button className="link" onClick={() => goTo("login")}>Use a different email</button>
        </>
      ) : (
        <button className="link" onClick={() => goTo(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "New here? Create an account" : "Already have an account? Log in"}
        </button>
      )}
    </div>
  );
}