"""Log file and the dialog shown for an unexpected exception.

A windowed executable has no console. Anything we cannot handle is written to
``worldclocks.log`` beside the configuration file and, when a Qt application
exists, shown in a short dialog.
"""

from __future__ import annotations

import logging
import sys
import traceback

from worldclocks.paths import log_path

_LOG_LIMIT = 512_000
_LOG_KEEP = 256_000
_LOGGER_NAME = "worldclocks"


def setup_logging() -> logging.Logger:
    path = log_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        _trim(path)
    except OSError:
        return logging.getLogger(_LOGGER_NAME)
    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(logging.INFO)
    already = any(
        isinstance(handler, logging.FileHandler) and handler.baseFilename == str(path) for handler in logger.handlers
    )
    if not already:
        try:
            handler = logging.FileHandler(path, encoding="utf-8")
        except OSError:
            return logger
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logger.addHandler(handler)
    logger.propagate = False
    return logger


def get_logger() -> logging.Logger:
    return logging.getLogger(_LOGGER_NAME)


def install_excepthook() -> None:
    def _hook(exc_type, exc, tb) -> None:
        report_exception(exc_type, exc, tb, fatal=True)

    sys.excepthook = _hook


def report_exception(exc_type, exc, tb, fatal: bool) -> None:
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        get_logger().error("unhandled exception\n%s", text)
    except Exception:
        pass
    try:
        _show_dialog(exc, fatal)
    except Exception:
        get_logger().exception("could not show the error dialog")


def _show_dialog(exc: BaseException, fatal: bool) -> None:
    from PySide6.QtWidgets import QApplication, QMessageBox

    if QApplication.instance() is None:
        return
    if fatal:
        lead = "World Clock Overlay could not continue."
    else:
        lead = "World Clock Overlay hit an unexpected error."
    box = QMessageBox()
    box.setIcon(QMessageBox.Icon.Critical)
    box.setWindowTitle("World Clock Overlay")
    box.setText(f"{lead}\n\n{type(exc).__name__}: {exc}\n\nDetails were written to:\n{log_path()}")
    box.exec()


def _trim(path) -> None:
    if not path.exists() or path.stat().st_size <= _LOG_LIMIT:
        return
    data = path.read_bytes()[-_LOG_KEEP:]
    path.write_bytes(b"\n... log trimmed ...\n" + data)
