"""Turn untrusted configuration values into safe in-range Python values."""

from __future__ import annotations

import math


def as_bool(value: object, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if value == 0:
            return False
        if value == 1:
            return True
        return default
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"1", "true", "yes", "on"}:
            return True
        if text in {"0", "false", "no", "off"}:
            return False
    return default


def as_int(value: object, default: int, low: int, high: int) -> int:
    number = _parse_int(value)
    if number is None:
        return default
    return max(low, min(high, number))


def as_optional_int(value: object, low: int, high: int) -> int | None:
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    number = _parse_int(value)
    if number is None:
        return None
    return max(low, min(high, number))


def as_float(value: object, default: float, low: float, high: float) -> float:
    if isinstance(value, bool) or value is None:
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number):
        return default
    return max(low, min(high, number))


def as_str(value: object, default: str, max_len: int) -> str:
    if not isinstance(value, str):
        return default
    text = value.strip()
    if not text:
        return default
    return text[:max_len]


def as_optional_str(value: object, max_len: int) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:max_len]


def _parse_int(value: object) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return int(text, 10)
        except ValueError:
            return None
    return None
