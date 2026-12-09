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
    assert body["is_verified"] is False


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



def register(client, email="new@gmail.com"):
    client.post("/auth/register", json={"email": email, "password": "password123"})


def test_unverified_user_cannot_log_in(client, sent_codes):
    register(client)
    response = client.post(
        "/auth/login", data={"username": "new@gmail.com", "password": "password123"}
    )
    assert response.status_code == 403


def test_verify_with_correct_code_logs_in(client, sent_codes):
    register(client)
    response = client.post(
        "/auth/verify-email", json={"email": "new@gmail.com", "code": sent_codes["new@gmail.com"]}
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["is_verified"] is True


def test_wrong_code_returns_400(client, sent_codes):
    register(client)
    response = client.post("/auth/verify-email", json={"email": "new@gmail.com", "code": "000000"})
    assert response.status_code == 400


def test_code_cannot_be_used_twice(client, sent_codes):
    register(client)
    payload = {"email": "new@gmail.com", "code": sent_codes["new@gmail.com"]}
    assert client.post("/auth/verify-email", json=payload).status_code == 200
    assert client.post("/auth/verify-email", json=payload).status_code == 400


def test_code_locked_after_too_many_wrong_attempts(client, sent_codes):
    register(client)
    real_code = sent_codes["new@gmail.com"]
    wrong_code = "000000" if real_code != "000000" else "111111"
    for _ in range(5):
        client.post("/auth/verify-email", json={"email": "new@gmail.com", "code": wrong_code})
    response = client.post("/auth/verify-email", json={"email": "new@gmail.com", "code": real_code})
    assert response.status_code == 400


def test_unknown_email_gets_same_error_as_wrong_code(client):
    response = client.post(
        "/auth/verify-email", json={"email": "nobody@gmail.com", "code": "123456"}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid or expired code"


def test_resend_respects_cooldown(client, sent_codes):
    register(client)
    first_code = sent_codes["new@gmail.com"]
    response = client.post("/auth/resend-code", json={"email": "new@gmail.com"})
    assert response.status_code == 202
    assert sent_codes["new@gmail.com"] == first_code  # too soon, no new code sent


def test_resend_for_unknown_email_looks_the_same(client):
    response = client.post("/auth/resend-code", json={"email": "nobody@gmail.com"})
    assert response.status_code == 202