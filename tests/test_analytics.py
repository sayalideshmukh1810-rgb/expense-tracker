from datetime import date
from decimal import Decimal

import pytest

from app.services.analytics import shift_month
from tests.helpers import add_expense, category_id



# ---------- Monthly summary ----------

def test_summary_compares_with_previous_month(auth_client):
    add_expense(auth_client, 100, "2026-10-10")
    add_expense(auth_client, 150, "2026-11-05")
    add_expense(auth_client, 50, "2026-11-20")

    body = auth_client.get("/analytics/summary", params={"month": "2026-11"}).json()

    assert Decimal(body["total"]) == Decimal("200")
    assert Decimal(body["previous_month_total"]) == Decimal("100")
    assert body["change_percent"] == 100.0
    assert body["expense_count"] == 2


def test_summary_change_is_null_when_previous_month_empty(auth_client):
    add_expense(auth_client, 100, "2026-10-10")
    body = auth_client.get("/analytics/summary", params={"month": "2026-10"}).json()
    assert Decimal(body["previous_month_total"]) == 0
    assert body["change_percent"] is None


def test_summary_rejects_invalid_month(auth_client):
    assert auth_client.get("/analytics/summary", params={"month": "2026-13"}).status_code == 422


# ---------- By category ----------

def test_by_category_percentages(auth_client):
    add_expense(auth_client, 300, "2026-11-05", category="Food")
    add_expense(auth_client, 100, "2026-11-06", category="Transport")

    body = auth_client.get(
        "/analytics/by-category", params={"from": "2026-11-01", "to": "2026-11-30"}
    ).json()

    assert Decimal(body["total"]) == Decimal("400")
    names = [c["name"] for c in body["categories"]]
    assert names == ["Food", "Transport"]          # biggest first
    assert body["categories"][0]["percent"] == 75.0
    assert body["categories"][1]["percent"] == 25.0


def test_by_category_rejects_reversed_dates(auth_client):
    response = auth_client.get(
        "/analytics/by-category", params={"from": "2026-11-30", "to": "2026-11-01"}
    )
    assert response.status_code == 422


def test_by_category_ignores_other_users(auth_client, other_auth_client):
    add_expense(other_auth_client, 999, "2026-11-05")
    body = auth_client.get(
        "/analytics/by-category", params={"from": "2026-11-01", "to": "2026-11-30"}
    ).json()
    assert body["categories"] == []


# ---------- Trend ----------

def test_trend_includes_empty_months_as_zero(auth_client):
    today = date.today()
    last_month = shift_month(today, -1)
    add_expense(auth_client, 500, last_month.replace(day=15))

    body = auth_client.get("/analytics/trend", params={"months": 3}).json()

    expected_labels = [shift_month(today, k).strftime("%Y-%m") for k in (-2, -1, 0)]
    assert [m["month"] for m in body] == expected_labels
    assert [Decimal(m["total"]) for m in body] == [Decimal("0"), Decimal("500"), Decimal("0")]


@pytest.mark.parametrize("months", [0, 25])
def test_trend_rejects_out_of_range_months(auth_client, months):
    assert auth_client.get("/analytics/trend", params={"months": months}).status_code == 422


# ---------- Budgets ----------

def test_put_budget_twice_updates_same_budget(auth_client):
    payload = {"category_id": category_id(auth_client, "Food"), "month": "2026-11", "limit_amount": 1000}
    first = auth_client.put("/budgets", json=payload).json()
    payload["limit_amount"] = 1200
    second = auth_client.put("/budgets", json=payload).json()

    assert second["id"] == first["id"]                      # same budget = upsert worked
    assert Decimal(second["limit_amount"]) == Decimal("1200")
    assert len(auth_client.get("/budgets", params={"month": "2026-11"}).json()) == 1


@pytest.mark.parametrize(
    "spent, expected_status",
    [(500, "ok"), (800, "warning"), (1100, "over_budget")],
)
def test_budget_status_labels(auth_client, spent, expected_status):
    auth_client.put(
        "/budgets",
        json={"category_id": category_id(auth_client, "Food"), "month": "2026-11", "limit_amount": 1000},
    )
    add_expense(auth_client, spent, "2026-11-10")

    body = auth_client.get("/analytics/budget-status", params={"month": "2026-11"}).json()
    assert body[0]["status"] == expected_status


def test_budget_with_no_spending_shows_zero(auth_client):
    auth_client.put(
        "/budgets",
        json={"category_id": category_id(auth_client, "Health"), "month": "2026-11", "limit_amount": 500},
    )
    body = auth_client.get("/analytics/budget-status", params={"month": "2026-11"}).json()
    assert Decimal(body[0]["spent"]) == 0
    assert body[0]["status"] == "ok"


def test_other_user_cannot_delete_my_budget(auth_client, other_auth_client):
    budget = auth_client.put(
        "/budgets",
        json={"category_id": category_id(auth_client, "Food"), "month": "2026-11", "limit_amount": 1000},
    ).json()
    assert other_auth_client.delete(f"/budgets/{budget['id']}").status_code == 404