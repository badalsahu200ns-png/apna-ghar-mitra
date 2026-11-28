"""
Repeatable Synthetic Demo Dataset Seeder.
Preserves user-entered records by default; requires --reset to wipe & re-seed.
"""
import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.database.seed import seed_database
from app.database.session import Base, SessionLocal, engine
import app.models  # noqa: F401


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed realistic Bhubaneswar synthetic demo data safely.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Explicitly wipe existing records and re-seed the synthetic demo dataset (dev/test only).",
    )
    args = parser.parse_args()

    if args.reset and settings.APP_ENV not in ("development", "test"):
        print("Refusing --reset outside development/test environment.")
        sys.exit(1)

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        res = seed_database(db, force_reset=args.reset, profile="full")
        print("Demo seed result:", res)
    finally:
        db.close()


if __name__ == "__main__":
    main()
