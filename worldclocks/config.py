"""Load, validate, repair, and atomically save ``config.json``."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from worldclocks.cities import choose_default_city
from worldclocks.coerce import as_bool, as_float, as_int, as_optional_int, as_optional_str, as_str
from worldclocks.hotkey import DEFAULT_SEQUENCE, canonical_hotkey
from worldclocks.logging_setup import get_logger
from worldclocks.paths import bundled_config_path, config_path, is_frozen

APP_NAME = "World Clock Overlay"
MIN_CITY_FONT_SIZE = 5
MIN_TIME_FONT_SIZE = 7
DEFAULT_CITY_FONT_SIZE = 11
DEFAULT_TIME_FONT_SIZE = 20
DEFAULT_CITY_WIDTH = 118
DEFAULT_CITY_HEIGHT = 50
DEFAULT_WINDOW_WIDTH = 240
DEFAULT_WINDOW_HEIGHT = 64
PLACEMENT_OFF = "off"
PLACEMENT_LINE = "line"
PLACEMENT_WINDOW = "window"
VALID_PLACEMENTS = {PLACEMENT_OFF, PLACEMENT_LINE, PLACEMENT_WINDOW}
VALID_THEMES = {"black", "white", "dark", "light", "custom"}
SAVE_DEBOUNCE_MS = 500
MIN_WINDOW_SCALE = 0.6
MAX_WINDOW_SCALE = 2.0
_COORD_LIMIT = 100_000
_MAX_CITIES = 1000

_save_timer = None
_save_pending_cfg: dict | None = None


@dataclass
class ConfigLoad:
    config: dict
    backup_path: str | None = None
    message: str | None = None


def ensure_config_next_to_exe() -> None:
    if not is_frozen():
        return
    destination = Path(config_path())
    if destination.exists():
        return
    bundled = bundled_config_path()
    if bundled is None or bundled == destination:
        return
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(bundled, destination)
    except OSError as exc:
        get_logger().warning("could not copy the default configuration: %s", exc)


def load_user_config() -> ConfigLoad:
    path = Path(config_path())
    if not path.exists():
        config = default_config()
        try:
            save_config_immediate(config)
        except OSError as exc:
            return ConfigLoad(config, message=f"Could not create {path.name} ({exc}).")
        return ConfigLoad(config)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        get_logger().error("could not read %s: %s", path, exc)
        return ConfigLoad(
            default_config(),
            message=f"Could not read {path.name} ({exc}). Starting with defaults for this session.",
        )
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return _recover(path, f"could not be read ({exc.msg})")
    if not isinstance(data, dict):
        return _recover(path, "did not contain a JSON object")
    return ConfigLoad(normalize_config(data))


def load_config() -> dict:
    """Return the normalized configuration, raising if the file cannot be used.

    Startup uses :func:`load_user_config`, which recovers. Tests and the
    Reload action use this stricter reader and report the exception themselves.
    """
    path = Path(config_path())
    if not path.exists():
        raise FileNotFoundError(f"Missing config file: {path}")
    try:
        text = path.read_text(encoding="utf-8-sig")
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name} is not valid JSON ({exc.msg}).") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} must contain a JSON object.")
    return normalize_config(data)


def default_config() -> dict:
    bundled = bundled_config_path()
    user = Path(config_path())
    if bundled is not None and bundled != user:
        try:
            data = json.loads(bundled.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                return normalize_config(data)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            get_logger().warning("bundled configuration could not be read: %s", exc)
    elif bundled is not None and bundled == user and user.is_file():
        # The source tree's config.json is the user file. When that file is the
        # one being recovered, fall through to the small built-in default.
        pass
    return normalize_config(_minimal_config())


def export_config(destination: str | Path, config: dict) -> None:
    target = Path(destination)
    payload = normalize_config(config)
    directory = target.parent if str(target.parent) else Path(".")
    directory.mkdir(parents=True, exist_ok=True)
    _replace_json(target, payload)


def import_config(source: str | Path) -> dict:
    path = Path(source)
    try:
        text = path.read_text(encoding="utf-8-sig")
        data = json.loads(text)
    except OSError as exc:
        raise ValueError(f"Could not read {path.name}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name} is not valid JSON ({exc.msg}).") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} must contain a JSON object.")
    return normalize_config(data)


def normalize_config(cfg: dict) -> dict:
    if not isinstance(cfg, dict):
        cfg = {}
    window_in = cfg.get("window") if isinstance(cfg.get("window"), dict) else {}
    display_in = cfg.get("display") if isinstance(cfg.get("display"), dict) else {}
    hotkey_in = cfg.get("hotkey") if isinstance(cfg.get("hotkey"), dict) else {}
    updates_in = cfg.get("updates") if isinstance(cfg.get("updates"), dict) else {}
    cities_in = cfg.get("cities") if isinstance(cfg.get("cities"), list) else []

    theme = as_str(display_in.get("theme"), "black", 20).lower()
    if theme not in VALID_THEMES:
        theme = "black"
    sequence = canonical_hotkey(hotkey_in.get("sequence")) or DEFAULT_SEQUENCE
    hotkey_enabled = as_bool(hotkey_in.get("enabled"), False)
    if canonical_hotkey(hotkey_in.get("sequence")) is None and hotkey_in.get("sequence") not in (None, ""):
        hotkey_enabled = False

    cities: list[dict] = []
    any_explicit = False
    for index, raw in enumerate(cities_in[:_MAX_CITIES]):
        city, explicit = _normalize_city(raw, index)
        if city is None:
            continue
        any_explicit = any_explicit or explicit
        cities.append(city)

    if not any_explicit and not any(city.get("enabled", False) for city in cities):
        default_city = choose_default_city(cities)
        if default_city is not None:
            default_city["placement"] = PLACEMENT_LINE
            default_city["enabled"] = True

    return {
        "window": {
            "opacity": as_float(window_in.get("opacity"), 0.82, 0.2, 1.0),
            "always_on_top": as_bool(window_in.get("always_on_top"), True),
            "snap_bottom_right": as_bool(window_in.get("snap_bottom_right"), True),
            "scale": as_float(window_in.get("scale"), 1.0, MIN_WINDOW_SCALE, MAX_WINDOW_SCALE),
            "width": as_int(window_in.get("width"), DEFAULT_WINDOW_WIDTH, 80, 4000),
            "height": as_int(window_in.get("height"), DEFAULT_WINDOW_HEIGHT, 36, 2000),
            "x": as_optional_int(window_in.get("x"), -_COORD_LIMIT, _COORD_LIMIT),
            "y": as_optional_int(window_in.get("y"), -_COORD_LIMIT, _COORD_LIMIT),
            "click_through": as_bool(window_in.get("click_through"), False),
            "lock_position": as_bool(window_in.get("lock_position"), False),
        },
        "display": {
            "show_seconds": as_bool(display_in.get("show_seconds"), False),
            "show_date": as_bool(display_in.get("show_date"), False),
            "show_utc_offset": as_bool(display_in.get("show_utc_offset"), False),
            "show_difference": as_bool(display_in.get("show_difference"), False),
            "show_day_night": as_bool(display_in.get("show_day_night"), False),
            "show_dst_notice": as_bool(display_in.get("show_dst_notice"), True),
            "use_24h": as_bool(display_in.get("use_24h"), True),
            "font_family": as_str(display_in.get("font_family"), "Segoe UI", 80),
            "font_size_city": as_int(display_in.get("font_size_city"), DEFAULT_CITY_FONT_SIZE, 6, 48),
            "font_size_time": as_int(display_in.get("font_size_time"), DEFAULT_TIME_FONT_SIZE, 8, 72),
            "theme": theme,
            "custom_background": _hex_color(display_in.get("custom_background"), "#141414"),
            "custom_text": _hex_color(display_in.get("custom_text"), "#FFFFFF"),
        },
        "hotkey": {"enabled": hotkey_enabled, "sequence": sequence},
        "updates": {"check": as_bool(updates_in.get("check"), False)},
        "cities": cities,
    }


def config_opacity(cfg: dict) -> float:
    return float(cfg.get("window", {}).get("opacity", 0.82))


def next_scale(current: float, delta_steps: float) -> float:
    return round(max(MIN_WINDOW_SCALE, min(MAX_WINDOW_SCALE, float(current) + delta_steps)), 2)


def scaled_dimension(current: int, old_scale: float, new_scale: float, minimum: int) -> int:
    if old_scale <= 0:
        return max(minimum, current)
    grown = round(current * (float(new_scale) / float(old_scale)))
    return max(minimum, grown)


def save_config(cfg: dict) -> None:
    global _save_timer, _save_pending_cfg
    _save_pending_cfg = cfg
    if _save_timer is None:
        from PySide6.QtCore import QTimer

        _save_timer = QTimer()
        _save_timer.setSingleShot(True)
        _save_timer.timeout.connect(_flush_save)
    if _save_timer.isActive():
        _save_timer.stop()
    _save_timer.start(SAVE_DEBOUNCE_MS)


def save_config_immediate(cfg: dict) -> None:
    global _save_pending_cfg
    _save_pending_cfg = cfg
    _flush_save()


def _flush_save() -> None:
    global _save_pending_cfg
    if _save_pending_cfg is None:
        return
    cfg = _save_pending_cfg
    _save_pending_cfg = None
    path = Path(config_path())
    try:
        _replace_json(path, cfg)
    except OSError as exc:
        get_logger().error("failed to save %s: %s", path, exc)


def _replace_json(path: Path, cfg: dict) -> None:
    directory = path.parent if str(path.parent) else Path(".")
    directory.mkdir(parents=True, exist_ok=True)
    tmp_path: str | None = None
    try:
        fd, tmp_path = tempfile.mkstemp(prefix=".config-", suffix=".tmp", dir=directory)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(cfg, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
        tmp_path = None
    finally:
        if tmp_path is not None:
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def _recover(path: Path, reason: str) -> ConfigLoad:
    backup = _backup_corrupt(path)
    config = default_config()
    try:
        save_config_immediate(config)
    except OSError as exc:
        get_logger().error("could not write a replacement configuration: %s", exc)
    where = backup.name if backup is not None else "a backup"
    message = f"{path.name} {reason}. A backup was saved as {where} and the defaults were restored."
    get_logger().error(message)
    return ConfigLoad(config, None if backup is None else str(backup), message)


def _backup_corrupt(path: Path) -> Path | None:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    candidate = path.with_name(f"{path.name}.bad-{stamp}")
    counter = 1
    while candidate.exists() and counter < 100:
        candidate = path.with_name(f"{path.name}.bad-{stamp}-{counter}")
        counter += 1
    try:
        shutil.copy2(path, candidate)
    except OSError as exc:
        get_logger().error("could not back up %s: %s", path, exc)
        return None
    return candidate


def _normalize_city(raw: object, index: int) -> tuple[dict | None, bool]:
    if not isinstance(raw, dict):
        return None, False
    explicit = raw.get("placement") in VALID_PLACEMENTS
    placement = raw.get("placement") if explicit else None
    if placement not in VALID_PLACEMENTS:
        placement = PLACEMENT_LINE if as_bool(raw.get("enabled"), False) else PLACEMENT_OFF
    window_in = raw.get("window") if isinstance(raw.get("window"), dict) else {}
    city = {
        "label": as_str(raw.get("label"), "Clock", 80),
        "timezone": as_str(raw.get("timezone"), "UTC", 80),
        "custom_label": as_optional_str(raw.get("custom_label"), 40),
        "placement": placement,
        "enabled": placement != PLACEMENT_OFF,
        "order": as_int(raw.get("order"), index, -_COORD_LIMIT, _COORD_LIMIT),
        "window": {
            "width": as_int(window_in.get("width"), DEFAULT_CITY_WIDTH, 40, 4000),
            "height": as_int(window_in.get("height"), DEFAULT_CITY_HEIGHT, 30, 2000),
            "scale": as_float(window_in.get("scale"), 1.0, MIN_WINDOW_SCALE, MAX_WINDOW_SCALE),
            "x": as_optional_int(window_in.get("x"), -_COORD_LIMIT, _COORD_LIMIT),
            "y": as_optional_int(window_in.get("y"), -_COORD_LIMIT, _COORD_LIMIT),
            "snap_bottom_right": as_bool(window_in.get("snap_bottom_right"), True),
        },
    }
    return city, explicit


def _hex_color(value: object, default: str) -> str:
    if not isinstance(value, str):
        return default
    text = value.strip()
    if len(text) != 7 or not text.startswith("#"):
        return default
    try:
        int(text[1:], 16)
    except ValueError:
        return default
    return text.upper()


def _minimal_config() -> dict:
    return {
        "cities": [
            {"label": "Tokyo", "timezone": "Asia/Tokyo", "placement": "line", "enabled": True},
            {"label": "London", "timezone": "Europe/London", "placement": "line", "enabled": True},
            {"label": "New York", "timezone": "America/New_York", "placement": "line", "enabled": True},
        ]
    }


def theme_is_light(theme_name: str) -> bool:
    return theme_name in {"white", "light"}


def theme_is_dark(theme_name: str) -> bool:
    return theme_name in {"black", "dark"}
