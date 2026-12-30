from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select, update

import app.routers.assistant as assistant_router
from app.config import settings
from app.models import User
from app.services import demo
from tests.conftest import TestingSessionLocal


def start_demo(client):
    response = client.post("/auth/demo")
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_demo_has_sample_data(client):
    headers = start_demo(client)
    assert client.get("/auth/me", headers=headers).json()["is_demo"] is True
    assert client.get("/expenses", headers=headers).json()["total"] > 50
    assert len(client.get("/analytics/budget-status", headers=headers).json()) == 3
    trend = client.get("/analytics/trend?months=6", headers=headers).json()
    assert all(float(m["total"]) > 0 for m in trend)


def test_real_user_is_not_demo(auth_client):
    assert auth_client.get("/auth/me").json()["is_demo"] is False


def test_each_visitor_gets_a_separate_account(client):
    first, second = start_demo(client), start_demo(client)
    expense = client.get("/expenses", headers=first).json()["items"][0]
    assert client.get(f"/expenses/{expense['id']}", headers=second).status_code == 404


def test_demo_can_be_disabled(client, monkeypatch):
    monkeypatch.setattr(settings, "demo_enabled", False)
    assert client.post("/auth/demo").status_code == 404


def test_demo_account_limit(client, monkeypatch):
    monkeypatch.setattr(demo, "MAX_DEMO_USERS", 1)
    start_demo(client)
    assert client.post("/auth/demo").status_code == 503


def test_only_expired_demo_accounts_are_deleted(auth_client):
    start_demo(auth_client)
    old = datetime.now(timezone.utc) - timedelta(days=2)
    with TestingSessionLocal() as db:
        db.execute(update(User).values(created_at=old))
        db.commit()
    start_demo(auth_client)
    with TestingSessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(User)) == 2  # real user + new demo
    assert auth_client.get("/auth/me").status_code == 200


@pytest.mark.parametrize("today", [date(2026, 3, 1), date(2028, 2, 29), date(2026, 12, 31)])
def test_sample_data_never_in_future(today):
    ids = {name: i for i, name in enumerate(demo.SAMPLE_SPENDING, start=1)}
    expenses = demo.sample_expenses(1, ids, today)
    assert max(e.spent_on for e in expenses) == today
    assert all(b.limit_amount > 0 for b in demo.sample_budgets(1, ids, expenses, today))


def test_demo_ai_questions_are_limited(client, monkeypatch):
    monkeypatch.setattr(assistant_router, "demo_quota", demo.DemoQuota(per_user=1))
    monkeypatch.setattr(
        assistant_router, "ask",
        lambda db, user_id, question: {"answer": "ok", "verified": True, "tools_used": []},
    )
    headers = start_demo(client)
    assert client.post("/assistant/ask", json={"question": "hi"}, headers=headers).status_code == 200
    assert client.post("/assistant/ask", json={"question": "hi"}, headers=headers).status_code == 429


def test_daily_quota_is_shared_by_all_demo_users():
    quota = demo.DemoQuota(per_user=5, per_day=2)
    assert [quota.allow(1), quota.allow(2), quota.allow(3)] == [True, True, False]
