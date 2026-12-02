from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.core.config import settings

is_sqlite = settings.DATABASE_URL.startswith("sqlite")

connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Dependency that provides a database session and safely closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables in the database and apply lightweight column upgrades."""
    import app.models  # noqa: F401 - ensure all ORM models are registered on Base.metadata
    Base.metadata.create_all(bind=engine)
    # Lightweight additive column check for existing local SQLite databases
    if is_sqlite:
        from sqlalchemy import inspect, text
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        if "analysis_jobs" in table_names:
            cols = {c["name"] for c in inspector.get_columns("analysis_jobs")}
            if "filename" not in cols:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE analysis_jobs ADD COLUMN filename VARCHAR(255)"))

