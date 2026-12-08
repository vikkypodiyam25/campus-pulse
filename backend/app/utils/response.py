"""Common response helpers.

Team ne abhi plain response_model (envelope ke bina) choose kiya hai, isliye
issues routes direct schemas return karte hain. `success()` tab use hoga jab
team envelope choose kare. HTTP error codes HTTPException se hi jaate rahenge.
"""
from math import ceil
from typing import Any


def success(data: Any = None, message: str = "OK") -> dict:
    return {"success": True, "message": message, "data": data}


def total_pages(total: int, page_size: int) -> int:
    return ceil(total / page_size) if page_size > 0 else 0
