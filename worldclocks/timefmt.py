"""Locale-independent clock text, offsets, and daylight-saving notices."""

from __future__ import annotations

from datetime import datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def format_clock_time(now: datetime, display_cfg: dict) -> str:
    """Format a clock time with locale-independent AM/PM.

    ``strftime("%p")`` follows the Windows regional format. Locales without
    AM/PM markers, including Polish, would otherwise show a 12-hour clock
    with a blank suffix.
    """
    show_seconds = bool(display_cfg.get("show_seconds", False))
    if display_cfg.get("use_24h", True):
        return now.strftime("%H:%M:%S" if show_seconds else "%H:%M")
    hour = now.hour % 12 or 12
    suffix = "AM" if now.hour < 12 else "PM"
    if show_seconds:
        return f"{hour}:{now.minute:02d}:{now.second:02d} {suffix}"
    return f"{hour}:{now.minute:02d} {suffix}"


def sample_time_text(display_cfg: dict) -> str:
    use_24h = display_cfg.get("use_24h", True)
    show_seconds = display_cfg.get("show_seconds", False)
    if use_24h:
        return "23:59:59" if show_seconds else "23:59"
    return "11:59:59 PM" if show_seconds else "11:59 PM"


def format_clock_date(moment: datetime) -> str:
    return f"{moment.day} {_MONTHS[moment.month - 1]}"


def format_utc_offset(moment: datetime) -> str:
    return "UTC" + _format_delta(moment.utcoffset() or timedelta(0), with_hours_suffix=False)


def format_zone_difference(city_time: datetime, local_time: datetime) -> str:
    city_off = city_time.utcoffset() or timedelta(0)
    local_off = local_time.utcoffset() or timedelta(0)
    return _format_delta(city_off - local_off, with_hours_suffix=True)


def is_daytime(moment: datetime) -> bool:
    return 7 <= moment.hour < 19


def milliseconds_until_next_tick(show_seconds: bool, now: datetime | None = None) -> int:
    """Wait until the next second, or the next minute when seconds are hidden.

    The floor of 50ms avoids a tight timer if the clock is read just before
    the boundary. The ceiling of 60s means a bad clock reading cannot stall
    updates for longer than a minute.
    """
    moment = now or datetime.now()
    if show_seconds:
        remain_ms = (1_000_000 - moment.microsecond) // 1000
        if moment.microsecond == 0:
            remain_ms = 1000
    else:
        remain_ms = ((59 - moment.second) * 1000) + ((1_000_000 - moment.microsecond) // 1000)
        if moment.second == 0 and moment.microsecond == 0:
            remain_ms = 60_000
    return max(50, min(60_000, remain_ms))


def dst_notice(timezone_name: str, now: datetime, within_days: int = 14) -> str | None:
    """Short label when the zone's UTC offset changes within ``within_days``."""
    try:
        zone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        return None
    moment = now if now.tzinfo is not None else now.replace(tzinfo=zone)
    hour_key = moment.astimezone(zone).strftime("%Y-%m-%dT%H")
    transition = _next_transition(timezone_name, hour_key)
    if transition is None:
        return None
    when = datetime.fromisoformat(transition)
    if when < moment:
        return None
    if when - moment > timedelta(days=within_days):
        return None
    local = when.astimezone(zone)
    return f"DST {format_clock_date(local)}"


@lru_cache(maxsize=256)
def _next_transition(timezone_name: str, hour_key: str) -> str | None:
    try:
        zone = ZoneInfo(timezone_name)
        start = datetime.fromisoformat(hour_key).replace(tzinfo=zone)
    except (ZoneInfoNotFoundError, ValueError):
        return None
    start_off = start.utcoffset()
    cursor = start + timedelta(hours=1)
    limit = start + timedelta(days=366)
    while cursor <= limit:
        if cursor.utcoffset() != start_off:
            return cursor.isoformat()
        cursor += timedelta(hours=1)
    return None


def clear_dst_cache() -> None:
    _next_transition.cache_clear()


def _format_delta(delta: timedelta, with_hours_suffix: bool) -> str:
    total = int(delta.total_seconds())
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    hours, remainder = divmod(total, 3600)
    minutes = remainder // 60
    if minutes:
        return f"{sign}{hours}:{minutes:02d}"
    if with_hours_suffix:
        return f"{sign}{hours}h"
    return f"{sign}{hours}"
