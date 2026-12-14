"""Pagination response helpers."""
from math import ceil


def total_pages(total: int, page_size: int) -> int:
    return ceil(total / page_size) if page_size > 0 else 0
