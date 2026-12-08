def category_id(client, name):
    categories = client.get("/categories").json()
    return next(c["id"] for c in categories if c["name"] == name)


def test_create_category_returns_201(auth_client):
    response = auth_client.post("/categories", json={"name": "Chai"})
    assert response.status_code == 201
    assert response.json()["name"] == "Chai"


def test_duplicate_name_is_case_insensitive(auth_client):
    response = auth_client.post("/categories", json={"name": "food"})  # "Food" already exists
    assert response.status_code == 409


def test_blank_name_returns_422(auth_client):
    response = auth_client.post("/categories", json={"name": "   "})
    assert response.status_code == 422


def test_rename_category(auth_client):
    cat_id = auth_client.post("/categories", json={"name": "Chai"}).json()["id"]
    response = auth_client.patch(f"/categories/{cat_id}", json={"name": "Tea"})
    assert response.status_code == 200
    assert response.json()["name"] == "Tea"


def test_delete_category_returns_204(auth_client):
    cat_id = auth_client.post("/categories", json={"name": "Chai"}).json()["id"]
    assert auth_client.delete(f"/categories/{cat_id}").status_code == 204


def test_cannot_delete_category_with_expenses(auth_client):
    food_id = category_id(auth_client, "Food")
    auth_client.post(
        "/expenses", json={"amount": 100, "category_id": food_id, "spent_on": "2026-11-05"}
    )
    response = auth_client.delete(f"/categories/{food_id}")
    assert response.status_code == 409


def test_other_user_cannot_touch_my_category(auth_client, other_auth_client):
    food_id = category_id(auth_client, "Food")
    assert other_auth_client.patch(f"/categories/{food_id}", json={"name": "Hacked"}).status_code == 404
    assert other_auth_client.delete(f"/categories/{food_id}").status_code == 404