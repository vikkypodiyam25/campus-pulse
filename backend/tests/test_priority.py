import pytest

from app.core.constants import Priority
from app.services.priority_service import calculate_priority


@pytest.mark.parametrize(
    "upvotes,expected",
    [(0, Priority.LOW), (2, Priority.LOW), (3, Priority.MEDIUM), (9, Priority.MEDIUM),
     (10, Priority.HIGH), (24, Priority.HIGH), (25, Priority.CRITICAL), (500, Priority.CRITICAL)],
)
def test_upvote_thresholds(upvotes, expected):
    assert calculate_priority(upvote_count=upvotes, age_days=0, category_name="Hostel") == expected


def test_urgent_category_bumps_one_level():
    assert calculate_priority(upvote_count=0, age_days=0, category_name="Campus Safety") == Priority.MEDIUM
    assert calculate_priority(upvote_count=3, age_days=0, category_name="Health & Hygiene") == Priority.HIGH


def test_stale_issue_bumps_one_level():
    assert calculate_priority(upvote_count=0, age_days=13, category_name="Mess") == Priority.LOW
    assert calculate_priority(upvote_count=0, age_days=14, category_name="Mess") == Priority.MEDIUM


def test_bumps_stack_but_cap_at_critical():
    assert calculate_priority(upvote_count=10, age_days=20, category_name="Safety") == Priority.CRITICAL
    assert calculate_priority(upvote_count=100, age_days=100, category_name="Safety") == Priority.CRITICAL


def test_missing_category_name_is_safe():
    assert calculate_priority(upvote_count=0, age_days=0, category_name=None) == Priority.LOW


def test_deterministic():
    args = dict(upvote_count=7, age_days=15, category_name="Security")
    assert calculate_priority(**args) == calculate_priority(**args)
