import app.routers.assistant as assistant_router

URL = "/assistant/ask"


def test_requires_login(client):
    assert client.post(URL, json={"question": "hi"}).status_code == 401


def test_blank_question_rejected(auth_client):
    assert auth_client.post(URL, json={"question": "   "}).status_code == 422


def test_passes_current_user_and_returns_answer(auth_client, monkeypatch):
    calls = []

    def fake_ask(db, user_id, question):
        calls.append((user_id, question))
        return {"answer": "You spent ₹350.50.", "verified": True, "retries": 0,
                "tools_used": ["spending_summary"]}

    monkeypatch.setattr(assistant_router, "ask", fake_ask)
    r = auth_client.post(URL, json={"question": "  How much this month?  "})

    assert r.status_code == 200
    assert r.json() == {"answer": "You spent ₹350.50.", "verified": True,
                        "tools_used": ["spending_summary"]}
    me = auth_client.get("/auth/me").json()
    assert calls == [(me["id"], "How much this month?")]


def test_not_configured_returns_503(auth_client):
    assert auth_client.post(URL, json={"question": "hi"}).status_code == 503


def test_llm_failure_returns_503(auth_client, monkeypatch):
    def broken_ask(db, user_id, question):
        raise Exception("503 UNAVAILABLE")

    monkeypatch.setattr(assistant_router, "ask", broken_ask)
    assert auth_client.post(URL, json={"question": "hi"}).status_code == 503