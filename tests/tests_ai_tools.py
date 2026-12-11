from decimal import Decimal

import pytest

from app.ai.tools import build_tools
from app.database import get_db
from app.main import app


@pytest.fixture
def db(client):
    # Reuse the same test-DB session override your API tests use
    gen = app.dependency_overrides[get_db]()
    session = next(gen)
    yield session
    gen.close()


def user_id(client) -> int:
    return client.get("/auth/me").json()["id"]


def tools_for(db, uid) -> dict:
    return {t.name: t for t in build_tools(db, uid)}


def add_spend(client, amount: str, spent_on: str):
    cat_id = client.get("/categories").json()[0]["id"]
    r = client.post("/expenses", json={"amount": amount, "category_id": cat_id, "spent_on": spent_on})
    assert r.status_code == 201, r.text


def test_llm_never_sees_user_id(db):
    for t in build_tools(db, user_id=1):
        assert "user_id" not in t.args


def test_bad_month_returns_error_instead_of_crashing(db):
    result = tools_for(db, 1)["spending_summary"].invoke({"month": "November"})
    assert "error" in result


def test_summary_tool_matches_data(auth_client, db):
    add_spend(auth_client, "250.00", "2026-11-05")
    add_spend(auth_client, "100.50", "2026-11-20")

    result = tools_for(db, user_id(auth_client))["spending_summary"].invoke({"month": "2026-11"})

    assert Decimal(result["total"]) == Decimal("350.50")
    assert result["expense_count"] == 2


def test_tools_only_see_their_own_users_data(auth_client, other_auth_client, db):
    add_spend(auth_client, "999.00", "2026-11-05")

    result = tools_for(db, user_id(other_auth_client))["spending_summary"].invoke({"month": "2026-11"})

    assert Decimal(result["total"]) == 0