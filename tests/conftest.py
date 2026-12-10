import logging
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Qt 6 looks for fonts inside the PySide6 package. The Windows wheel does not
# ship that folder, and the runner warning is not an application fault.
if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"))
elif sys.platform == "darwin":
    for _font_dir in ("/System/Library/Fonts/Supplemental", "/System/Library/Fonts", "/Library/Fonts"):
        if os.path.isdir(_font_dir):
            os.environ.setdefault("QT_QPA_FONTDIR", _font_dir)
            break

import pytest
from PySide6.QtCore import QtMsgType, qInstallMessageHandler


@pytest.fixture(autouse=True)
def _fail_on_qt_warnings_and_log_errors(request):
    """Any Qt warning fails the test. GUI tests also fail on a worldclocks error.

    Offscreen and minimal plugins log "This plugin does not support …" for
    raise() and size hints. Those lines are the platform, not an app fault.
    Config tests log an error on purpose when a file is unreadable.
    """
    warnings: list[str] = []

    def handler(mode, _context, message):
        text = str(message)
        if "This plugin does not support" in text:
            return
        # Offscreen macOS names Qt's generic family even when the app does not.
        # A warning for any other missing family, including Segoe UI, still fails.
        if "Populating font family aliases" in text and '"Sans Serif"' in text:
            return
        if mode in {QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg}:
            warnings.append(text)

    previous = qInstallMessageHandler(handler)
    records: list[logging.LogRecord] = []

    class _Catch(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            if record.levelno >= logging.ERROR and record.name.startswith("worldclocks"):
                records.append(record)

    catch = _Catch()
    logging.getLogger("worldclocks").addHandler(catch)
    yield
    logging.getLogger("worldclocks").removeHandler(catch)
    qInstallMessageHandler(previous)
    assert warnings == [], warnings
    if request.module.__name__.startswith("tests.test_gui"):
        assert records == [], [record.getMessage() for record in records]


@pytest.fixture(autouse=True)
def _reset_clock_save_state():
    """Stop a debounced save before a config-path patch is removed."""
    yield
    from worldclocks import config as config_mod

    timer = config_mod._save_timer
    if timer is not None and timer.isActive():
        timer.stop()
    config_mod._save_pending_cfg = None
