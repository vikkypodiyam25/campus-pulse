"""Resolved issues ko N din baad auto-close karta hai.

Usage (backend/ folder se):
    python -m scripts.close_resolved --dry-run          # sirf dikhao, kuch change nahi
    python -m scripts.close_resolved --days 7           # asli close
"""
import argparse
from typing import List

from app.crud import issue as crud
from app.core.constants import IssueStatus
from app.services.workflow_service import apply_status_change
from app.utils.time_utils import days_ago

DEFAULT_DAYS = 7


def close_resolved_issues(db, days: int = DEFAULT_DAYS, dry_run: bool = False) -> List[int]:
    """Return: un issue ids ki list jo close hue (ya dry-run mein hote)."""
    issues = crud.list_resolved_before(db, days_ago(days))
    ids = [i.id for i in issues]
    if dry_run:
        return ids
    for issue in issues:
        apply_status_change(
            db, issue, IssueStatus.CLOSED, actor_id=None,  # None = system job
            note=f"Auto-closed after {days} days in resolved",
        )
    return ids


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Close issues that stayed resolved for N days")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    from app.db.database import SessionLocal
    db = SessionLocal()
    try:
        ids = close_resolved_issues(db, args.days, args.dry_run)
    finally:
        db.close()
    verb = "Would close" if args.dry_run else "Closed"
    print(f"{verb} {len(ids)} issue(s): {ids}")


if __name__ == "__main__":
    main()
