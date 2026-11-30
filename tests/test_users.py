import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


client = TestClient(app)

USER = {
    "username": "jdoe",
    "password": "s3curePass!",
    "name": "Jane Doe",
    "email": "jane@example.com",
    "home_address": "11200 SW 8th St, Miami, FL",
}
CARD = {
    "card_holder": "Jane Doe",
    "card_number": "4111 1111 1111 1111",
    "expiration_month": 12,
    "expiration_year": 2030,
    "cvv": "123",
}


def create_user(**overrides):
    return client.post("/users", json={**USER, **overrides})


# US-1: Create a user
def test_create_user_returns_201_without_password():
    r = create_user()
    assert r.status_code == 201
    body = r.json()
    assert body["username"] == "jdoe"
    assert "password" not in body and "password_hash" not in body


def test_create_user_only_required_fields():
    r = client.post("/users", json={"username": "minimal", "password": "password123"})
    assert r.status_code == 201
    assert r.json()["email"] is None


def test_duplicate_username_returns_409():
    create_user()
    assert create_user().status_code == 409


def test_missing_password_returns_422():
    assert client.post("/users", json={"username": "nopass"}).status_code == 422


def test_invalid_email_returns_422():
    assert create_user(email="not-an-email").status_code == 422


# US-2: Retrieve a user
def test_get_user():
    create_user()
    r = client.get("/users/jdoe")
    assert r.status_code == 200
    assert r.json()["home_address"] == USER["home_address"]


def test_get_unknown_user_returns_404():
    assert client.get("/users/ghost").status_code == 404


# US-3: Update a user (all fields except email)
def test_update_name_and_address():
    create_user()
    r = client.patch("/users/jdoe", json={"name": "Jane Q. Doe", "home_address": "Coral Gables"})
    assert r.status_code == 200
    assert r.json()["name"] == "Jane Q. Doe"
    assert r.json()["email"] == USER["email"]


def test_update_email_is_rejected():
    create_user()
    r = client.patch("/users/jdoe", json={"email": "new@example.com"})
    assert r.status_code == 400
    assert client.get("/users/jdoe").json()["email"] == USER["email"]


def test_update_password_changes_hash():
    from app.models import User
    from app.security import verify_password

    create_user()
    assert client.patch("/users/jdoe", json={"password": "brandNewPass1"}).status_code == 200
    db = TestingSession()
    user = db.query(User).filter_by(username="jdoe").one()
    assert verify_password("brandNewPass1", user.password_hash)
    db.close()


def test_update_empty_body_returns_400():
    create_user()
    assert client.patch("/users/jdoe", json={}).status_code == 400


def test_update_unknown_user_returns_404():
    assert client.patch("/users/ghost", json={"name": "x"}).status_code == 404


# US-4: Create a credit card for a user
def test_create_credit_card_masks_number():
    create_user()
    r = client.post("/users/jdoe/credit-cards", json=CARD)
    assert r.status_code == 201
    body = r.json()
    assert body["last_four"] == "1111"
    assert "card_number" not in body and "cvv" not in body


def test_credit_card_unknown_user_returns_404():
    assert client.post("/users/ghost/credit-cards", json=CARD).status_code == 404


def test_credit_card_bad_checksum_returns_422():
    create_user()
    r = client.post("/users/jdoe/credit-cards", json={**CARD, "card_number": "4111111111111112"})
    assert r.status_code == 422


def test_expired_card_returns_422():
    create_user()
    r = client.post(
        "/users/jdoe/credit-cards",
        json={**CARD, "expiration_month": 1, "expiration_year": 2020},
    )
    assert r.status_code == 422
