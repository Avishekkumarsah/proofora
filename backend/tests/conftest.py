import os
import tempfile
import uuid
import pytest

# Configure isolated temporary database BEFORE importing app modules
_test_tmp_dir = tempfile.mkdtemp(prefix="verity_pytest_")
_test_db_path = os.path.join(_test_tmp_dir, "test_verity.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_test_db_path}"
os.environ["ENABLE_ML_MODELS"] = "false"

from app.core.database import SessionLocal, init_db  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.auth_service import register_user  # noqa: E402
from app.schemas.user import UserRegister  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_isolated_test_db():
    """Initialize isolated test SQLite database with a default test user."""
    init_db()
    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            register_user(
                db,
                UserRegister(
                    email=f"seed_{uuid.uuid4().hex[:6]}@verity.org",
                    password="SeedPassword123!",
                    display_name="Pytest Seed User",
                ),
            )
    finally:
        db.close()
    yield
