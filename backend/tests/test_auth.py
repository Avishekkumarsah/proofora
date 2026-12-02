import pytest
from app.core.database import SessionLocal, init_db
from app.models.user import User
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from app.services.auth_service import register_user, authenticate_user
from app.schemas.user import UserRegister


@pytest.fixture(scope="module")
def db():
    init_db()
    session = SessionLocal()
    yield session
    session.close()


def test_password_hashing():
    raw_pass = "VerityStrongSecret!99"
    h = hash_password(raw_pass)
    assert h != raw_pass
    assert verify_password(raw_pass, h) is True
    assert verify_password("WrongPassword!", h) is False


def test_jwt_generation_and_decoding():
    token = create_access_token(subject="user-12345", role="researcher")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "user-12345"
    assert payload["role"] == "researcher"


def test_user_registration_and_authentication(db):
    import uuid
    unique_email = f"analyst_{uuid.uuid4().hex[:8]}@verity.org"
    data = UserRegister(
        email=unique_email,
        password="MySecretPassword#2026",
        display_name="Forensic Analyst"
    )
    user = register_user(db, data)
    assert user.id is not None
    assert user.email == unique_email

    # Authenticate successfully
    auth_user = authenticate_user(db, unique_email, "MySecretPassword#2026")
    assert auth_user is not None
    assert auth_user.id == user.id

    # Authenticate failure
    assert authenticate_user(db, unique_email, "IncorrectPassword") is None
