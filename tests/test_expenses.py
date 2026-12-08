import pytest


def category_id(client, name):
    categories = client.get("/categories").json()
    return next(c["id"] for c in categories if c["name"] == name)


def add_expense(client, amount, spent_on, category="Food", note=None):
    return client.post(
        "/expenses",
        json={
            "amount": amount,
            "category_id": category_id(client, category),
            "spent_on": spent_on,
            "note": note,
        },
    )


def test_create_expense_includes_category_name(auth_client):
    response = add_expense(auth_client, 250.50, "2026-11-05", note="lunch")
    assert response.status_code == 201
    body = response.json()
    assert body["amount"] == "250.50"
    assert body["category"]["name"] == "Food"


@pytest.mark.parametrize("amount", [0, -10, 10.999])
def test_invalid_amount_returns_422(auth_client, amount):
    assert add_expense(auth_client, amount, "2026-11-05").status_code == 422


def test_future_date_returns_422(auth_client):
    assert add_expense(auth_client, 100, "2099-01-01").status_code == 422


def test_cannot_use_another_users_category(auth_client, other_auth_client):
    their_food = category_id(other_auth_client, "Food")
    response = auth_client.post(
        "/expenses", json={"amount": 100, "category_id": their_food, "spent_on": "2026-11-05"}
    )
    assert response.status_code == 404


def test_list_filters_by_date(auth_client):
    add_expense(auth_client, 100, "2026-11-05")
    add_expense(auth_client, 200, "2026-12-01")
    response = auth_client.get("/expenses", params={"from": "2026-12-01", "to": "2026-12-31"})
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["amount"] == "200.00"


def test_pagination(auth_client):
    for day in ["2026-11-01", "2026-11-02", "2026-11-03"]:
        add_expense(auth_client, 100, day)

    page1 = auth_client.get("/expenses", params={"limit": 2, "page": 1}).json()
    page2 = auth_client.get("/expenses", params={"limit": 2, "page": 2}).json()

    assert page1["total"] == 3
    assert len(page1["items"]) == 2
    assert len(page2["items"]) == 1
    assert page1["items"][0]["spent_on"] == "2026-11-03"  # newest first


def test_patch_changes_only_sent_fields(auth_client):
    expense_id = add_expense(auth_client, 100, "2026-11-05", note="lunch").json()["id"]
    response = auth_client.patch(f"/expenses/{expense_id}", json={"amount": 300})
    body = response.json()
    assert body["amount"] == "300.00"
    assert body["note"] == "lunch"  # untouched


def test_patch_null_note_clears_it(auth_client):
    expense_id = add_expense(auth_client, 100, "2026-11-05", note="lunch").json()["id"]
    response = auth_client.patch(f"/expenses/{expense_id}", json={"note": None})
    assert response.json()["note"] is None


def test_patch_null_amount_returns_422(auth_client):
    expense_id = add_expense(auth_client, 100, "2026-11-05").json()["id"]
    response = auth_client.patch(f"/expenses/{expense_id}", json={"amount": None})
    assert response.status_code == 422


def test_other_user_cannot_see_my_expense(auth_client, other_auth_client):
    expense_id = add_expense(auth_client, 100, "2026-11-05").json()["id"]
    assert other_auth_client.get(f"/expenses/{expense_id}").status_code == 404
    assert other_auth_client.delete(f"/expenses/{expense_id}").status_code == 404
    assert other_auth_client.get("/expenses").json()["total"] == 0