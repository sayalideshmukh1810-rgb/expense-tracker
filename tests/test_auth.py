def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"


def test_register_returns_user_without_password(client):
    response = client.post(
        "/auth/register", json={"email": "new@gmail.com", "password": "password123"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@gmail.com"
    assert "password" not in body
    assert "password_hash" not in body


def test_register_creates_seven_default_categories(auth_client):
    response = auth_client.get("/categories")
    assert response.status_code == 200
    assert len(response.json()) == 7


def test_duplicate_email_returns_409(client):
    payload = {"email": "dup@gmail.com", "password": "password123"}
    client.post("/auth/register", json=payload)
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 409


def test_short_password_returns_422(client):
    response = client.post("/auth/register", json={"email": "a@gmail.com", "password": "123"})
    assert response.status_code == 422


def test_disposable_email_returns_422(client):
    response = client.post(
        "/auth/register", json={"email": "a@mailinator.com", "password": "password123"}
    )
    assert response.status_code == 422


def test_login_with_wrong_password_returns_401(client):
    client.post("/auth/register", json={"email": "b@gmail.com", "password": "password123"})
    response = client.post(
        "/auth/login", data={"username": "b@gmail.com", "password": "wrongpassword"}
    )
    assert response.status_code == 401


def test_me_without_token_returns_401(client):
    assert client.get("/auth/me").status_code == 401


def test_me_with_token_returns_current_user(auth_client):
    response = auth_client.get("/auth/me")
    assert response.status_code == 200
    assert response.json()["email"] == "test@gmail.com"