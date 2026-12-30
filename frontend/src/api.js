const API_URL = import.meta.env.VITE_API_URL;

export function getToken() {
  return localStorage.getItem("token");
}

export function setToken(token) {
  localStorage.setItem("token", token);
}

export function clearToken() {
  localStorage.removeItem("token");
}

export async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });

  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401) clearToken();
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail[0]?.msg
          : "Something went wrong";
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return data;
}

export async function login(email, password) {
  const body = new URLSearchParams({ username: email, password });
  const data = await apiFetch("/auth/login", { method: "POST", body });
  setToken(data.access_token);
}

export async function startDemo() {
  const data = await apiFetch("/auth/demo", { method: "POST" });
  setToken(data.access_token);
}

export async function askAssistant(question) {
  return apiFetch("/assistant/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
}

export async function register(email, password) {
  await apiFetch("/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
}

export async function verifyEmail(email, code) {
  const data = await apiFetch("/auth/verify-email", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, code }),
  });
  setToken(data.access_token);
}

export async function resendCode(email) {
  await apiFetch("/auth/resend-code", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
}