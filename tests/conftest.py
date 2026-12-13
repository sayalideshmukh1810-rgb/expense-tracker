import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import get_db
from app.main import app
from app.models import Base

# Safety: never run tests against the real database.
assert settings.test_database_url, "Set TEST_DATABASE_URL in .env"
assert settings.test_database_url != settings.database_url, "Test DB must differ from the real DB"

# No DNS lookups during tests: faster, and works offline.
settings.check_email_deliverability = False
settings.brevo_api_key = None
settings.gemini_api_key = None

engine = create_engine(settings.test_database_url)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False)


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def clean_tables():
    yield
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE users, categories, expenses, budgets RESTART IDENTITY CASCADE"))


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sent_codes(monkeypatch):
    codes = {}
    monkeypatch.setattr(
        "app.verification.deliver_code",
        lambda email, code: codes.__setitem__(email, code),
    )
    return codes

def signup_and_verify(test_client, sent_codes, email):
    test_client.post("/auth/register", json={"email": email, "password": "password123"})
    response = test_client.post(
        "/auth/verify-email", json={"email": email, "code": sent_codes[email]}
    )
    test_client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"


@pytest.fixture
def auth_client(client, sent_codes):
    signup_and_verify(client, sent_codes, "test@gmail.com")
    return client


@pytest.fixture
def other_auth_client(client, sent_codes):
    with TestClient(app) as other:
        signup_and_verify(other, sent_codes, "other@gmail.com")
        yield other