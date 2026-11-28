"""
Safe SQLite Online Backup & Restore Utility for Apna Ghar Mitra.

Usage:
  python scripts/backup_restore.py backup --output backups/agm_backup.db
  python scripts/backup_restore.py restore --input backups/agm_backup.db --yes
"""
import argparse
import shutil
import sqlite3
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings


def _sqlite_path_from_url(db_url: str) -> Path:
    if not db_url.startswith("sqlite:///"):
        raise RuntimeError(f"Backup utility supports SQLite URLs only (got {db_url})")
    raw = db_url.replace("sqlite:///", "", 1)
    return Path(raw).resolve()


def backup_db(output_path: Path, source_path: Path) -> None:
    if not source_path.exists():
        raise FileNotFoundError(f"Source database not found: {source_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(str(source_path))
    dst = sqlite3.connect(str(output_path))
    try:
        src.backup(dst)
        integrity = dst.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Backup integrity check failed: {integrity}")
    finally:
        dst.close()
        src.close()
    print(f"Backup completed and verified: {output_path} ({output_path.stat().st_size} bytes)")


def restore_db(input_path: Path, target_path: Path, confirmed: bool) -> None:
    if not confirmed:
        print("Refusing destructive restore without --yes confirmation flag.")
        sys.exit(1)
    if not input_path.exists():
        raise FileNotFoundError(f"Backup file not found: {input_path}")

    check_conn = sqlite3.connect(str(input_path))
    try:
        integrity = check_conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Backup file failed integrity check: {integrity}")
    finally:
        check_conn.close()

    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists():
        pre_restore = target_path.with_suffix(".pre_restore.bak")
        shutil.copy2(target_path, pre_restore)
        print(f"Saved pre-restore safety snapshot to {pre_restore}")

    src = sqlite3.connect(str(input_path))
    dst = sqlite3.connect(str(target_path))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    print(f"Restore completed successfully into {target_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Apna Ghar Mitra SQLite Backup & Restore Utility")
    sub = parser.add_subparsers(dest="command", required=True)

    b_parser = sub.add_parser("backup", help="Create a hot online backup of the SQLite database")
    b_parser.add_argument("--output", required=True, help="Destination backup .db file path")

    r_parser = sub.add_parser("restore", help="Restore SQLite database from a verified backup")
    r_parser.add_argument("--input", required=True, help="Source backup .db file path")
    r_parser.add_argument("--yes", action="store_true", help="Confirm overwriting target database")

    args = parser.parse_args()
    db_path = _sqlite_path_from_url(settings.DATABASE_URL)

    if args.command == "backup":
        backup_db(Path(args.output).resolve(), db_path)
    elif args.command == "restore":
        restore_db(Path(args.input).resolve(), db_path, args.yes)


if __name__ == "__main__":
    main()
