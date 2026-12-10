"""Startup check used by the frozen executable and CI.

This module does not import Qt, so it can run in a windowed build without
opening a window or touching the display.
"""

from __future__ import annotations

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from worldclocks.config import ensure_config_next_to_exe, load_user_config


def run_self_test() -> int:
    try:
        ensure_config_next_to_exe()
        loaded = load_user_config()
        cities = loaded.config.get("cities") or []
        if not cities:
            return 1
        ZoneInfo(str(cities[0].get("timezone", "UTC")))
    except (OSError, ValueError, ZoneInfoNotFoundError):
        return 1
    return 0
