import os
from decimal import Decimal

import pytest

from app.ai.agent import extract_numbers
from app.config import Settings, settings

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.getenv("RUN_LIVE_AI") != "1", reason="set RUN_LIVE_AI=1 to call real Gemini"),
]

URL = "/assistant/ask"
QUESTION = "How much did I spend in November 2026?"


@pytest.fixture(autouse=True)
def real_gemini_key(monkeypatch):
    key = Settings().gemini_api_key  # re-read .env, ignoring conftest's None
    if not key:
        pytest.skip("GEMINI_API_KEY not set in .env")
    monkeypatch.setattr(settings, "gemini_api_key", key)


def add_spend(client, amount: str, spent_on: str):
    cat_id = client.get("/categories").json()[0]["id"]
    r = client.post("/expenses", json={"amount": amount, "category_id": cat_id, "spent_on": spent_on})
    assert r.status_code == 201, r.text


def test_real_answer_uses_real_data(auth_client):
    add_spend(auth_client, "250.00", "2026-11-05")
    add_spend(auth_client, "100.50", "2026-11-20")

    r = auth_client.post(URL, json={"question": QUESTION})

    assert r.status_code == 200, r.text
    body = r.json()
    assert body["verified"] is True
    assert "spending_summary" in body["tools_used"] or "spending_by_category" in body["tools_used"]
    assert Decimal("350.50") in extract_numbers(body["answer"]), body["answer"]


def test_real_answer_never_leaks_other_users_data(auth_client, other_auth_client):
    add_spend(auth_client, "999.00", "2026-11-05")

    r = other_auth_client.post(URL, json={"question": QUESTION})

    assert r.status_code == 200, r.text
    assert Decimal("999") not in extract_numbers(r.json()["answer"]), r.json()["answer"]