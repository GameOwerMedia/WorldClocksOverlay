"""Locations for the executable, configuration, and log file."""

from __future__ import annotations

import sys
from pathlib import Path

CONFIG_FILE_NAME = "config.json"
LOG_FILE_NAME = "worldclocks.log"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_base_dir() -> Path:
    """Directory that holds the user's ``config.json``.

    A frozen build keeps the file next to the executable. A source checkout
    keeps it at the repository root, next to this package.
    """
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def config_path() -> str:
    return str(app_base_dir() / CONFIG_FILE_NAME)


def log_path() -> Path:
    return Path(config_path()).with_name(LOG_FILE_NAME)


def bundle_dir() -> Path | None:
    if is_frozen():
        raw = getattr(sys, "_MEIPASS", None)
        return Path(raw) if raw else None
    return app_base_dir()


def bundled_config_path() -> Path | None:
    root = bundle_dir()
    if root is None:
        return None
    candidate = root / CONFIG_FILE_NAME
    return candidate if candidate.is_file() else None
