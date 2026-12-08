"""Priority rules (deterministic + testable). Team-agreed rules:

1. Base level upvotes se:   >=25 critical | >=10 high | >=3 medium | else low
2. Urgent category (safety/security/health/harassment/fire) => +1 level
3. Issue 14+ din se unresolved => +1 level
Max level = critical.
"""
from typing import Optional

from app.core.constants import Priority

PRIORITY_ORDER = [Priority.LOW, Priority.MEDIUM, Priority.HIGH, Priority.CRITICAL]
PRIORITY_RANK = {p: i for i, p in enumerate(PRIORITY_ORDER)}

UPVOTE_THRESHOLDS = [(25, Priority.CRITICAL), (10, Priority.HIGH), (3, Priority.MEDIUM)]
URGENT_CATEGORY_KEYWORDS = ("safety", "security", "health", "harassment", "fire")
STALE_AFTER_DAYS = 14


def _bump(priority: str, levels: int = 1) -> str:
    idx = min(PRIORITY_RANK[priority] + levels, len(PRIORITY_ORDER) - 1)
    return PRIORITY_ORDER[idx]


def is_urgent_category(category_name: Optional[str]) -> bool:
    name = (category_name or "").lower()
    return any(k in name for k in URGENT_CATEGORY_KEYWORDS)


def calculate_priority(*, upvote_count: int, age_days: int, category_name: Optional[str]) -> str:
    level = Priority.LOW
    for threshold, p in UPVOTE_THRESHOLDS:
        if upvote_count >= threshold:
            level = p
            break
    if is_urgent_category(category_name):
        level = _bump(level)
    if age_days >= STALE_AFTER_DAYS:
        level = _bump(level)
    return level
