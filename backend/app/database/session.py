from pathlib import Path
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings


def _ensure_sqlite_dir(db_url: str) -> None:
    if db_url.startswith("sqlite:///"):
        raw_path = db_url.replace("sqlite:///", "", 1)
        if raw_path and raw_path != ":memory:":
            Path(raw_path).parent.mkdir(parents=True, exist_ok=True)


_ensure_sqlite_dir(settings.DATABASE_URL)

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    future=True,
)

if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()


def ensure_schema_compatibility(target_engine=engine) -> None:
    """Safely apply additive column migrations for existing SQLite databases."""
    inspector = inspect(target_engine)
    if "users" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("users")}
        with target_engine.begin() as conn:
            if "role" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(32) NOT NULL DEFAULT 'admin'"))
            if "preferred_en_voice" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN preferred_en_voice VARCHAR(32) NOT NULL DEFAULT 'af_heart'"))
            if "preferred_hi_voice" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN preferred_hi_voice VARCHAR(32) NOT NULL DEFAULT 'hf_alpha'"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
