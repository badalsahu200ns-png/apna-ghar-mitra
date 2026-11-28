"""
Database initialization & development demo-reset CLI script.
Usage:
  python scripts/init_db.py           # Initialize tables & seed if empty
  python scripts/init_db.py --reset   # Explicitly reset demo data (dev/test only)
"""
import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.database.seed import seed_database
from app.database.session import Base, SessionLocal, engine, ensure_schema_compatibility
import app.models  # noqa: F401


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize or reset Apna Ghar Mitra demo database.")
    parser.add_argument("--reset", action="store_true", help="Explicitly wipe and re-seed demo data (development only).")
    args = parser.parse_args()

    if args.reset and settings.APP_ENV not in ("development", "test"):
        print("Refusing --reset outside development/test environment.")
        sys.exit(1)

    Base.metadata.create_all(bind=engine)
    ensure_schema_compatibility(engine)
    db = SessionLocal()
    try:
        res = seed_database(db, force_reset=args.reset)
        print("Database status:", res)
    finally:
        db.close()


if __name__ == "__main__":
    main()
