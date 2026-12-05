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


def test_http_workspace_routes_require_authentication():
    from fastapi import HTTPException
    from fastapi.routing import APIRoute
    from fastapi.security import HTTPAuthorizationCredentials
    from app.main import app
    from app.services.auth_service import get_current_user

    db = SessionLocal()
    try:
        # Missing token must return 401 Unauthorized
        with pytest.raises(HTTPException) as exc_missing:
            get_current_user(credentials=None, db=db)
        assert exc_missing.value.status_code == 401

        # Invalid/tampered JWT must return 401 Unauthorized
        with pytest.raises(HTTPException) as exc_bad:
            get_current_user(
                credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid.token.value"),
                db=db,
            )
        assert exc_bad.value.status_code == 401
    finally:
        db.close()

    def _collect_dep_calls(dependant):
        calls = {d.call for d in dependant.dependencies}
        for sub in dependant.dependencies:
            calls |= _collect_dep_calls(sub)
        return calls

    resolved_routes = []
    for r in app.routes:
        if hasattr(r, "effective_route_contexts"):
            for ctx in r.effective_route_contexts():
                resolved_routes.append((ctx, ctx.path))
        elif isinstance(r, APIRoute):
            resolved_routes.append((r, r.path))

    route_deps = {
        (list(route.methods)[0] if route.methods else "GET", full_path): _collect_dep_calls(route.dependant)
        for route, full_path in resolved_routes
        if hasattr(route, "dependant")
    }

    for protected_prefix in ("/api/v1/media/", "/api/v1/matches/", "/api/v1/assets", "/api/v1/blockchain/anchor"):
        matching = [path for (_, path), _ in route_deps.items() if path.startswith(protected_prefix)]
        assert matching, f"Expected routes under {protected_prefix}"
        for (_, path), deps in route_deps.items():
            if path.startswith(protected_prefix):
                assert get_current_user in deps, f"Route {path} must require get_current_user"

    # Public routes must stay accessible without authentication
    for public_path in ("/health", "/api/v1/verify/file", "/api/v1/verify/{asset_uuid}", "/api/v1/blockchain/verify"):
        matched_deps = [deps for (_, p), deps in route_deps.items() if p == public_path]
        assert matched_deps, f"Missing public route {public_path}"
        assert all(get_current_user not in deps for deps in matched_deps)
