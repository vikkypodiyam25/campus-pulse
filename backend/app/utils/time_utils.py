"""UTC / timezone-aware time helpers. Hamesha UTC mein store karo."""
from datetime import datetime, timedelta, timezone


def utcnow() -> datetime:
    """Current time, timezone-aware (UTC)."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Naive datetime (e.g. SQLite se aaya) ko UTC-aware bana deta hai."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def days_since(dt: datetime | None, now: datetime | None = None) -> int:
    """dt se ab tak kitne poore din hue (negative nahi hoga)."""
    if dt is None:
        return 0
    now = now or utcnow()
    return max((now - ensure_utc(dt)).days, 0)


def days_ago(days: int) -> datetime:
    """Ab se `days` din pehle ka UTC time."""
    return utcnow() - timedelta(days=days)
