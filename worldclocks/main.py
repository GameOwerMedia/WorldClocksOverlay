"""Process entry point. Qt is imported only when the window is actually started."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in arguments:
        from worldclocks.selftest import run_self_test

        return run_self_test()
    return _run_gui()


def _run_gui() -> int:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication, QMessageBox

    from worldclocks.config import APP_NAME, ensure_config_next_to_exe, load_user_config
    from worldclocks.instance import claim_single_instance
    from worldclocks.logging_setup import get_logger, install_excepthook, report_exception, setup_logging
    from worldclocks.manager import ClockManager
    from worldclocks.ui.messages import show_message

    setup_logging()
    install_excepthook()
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    try:
        instance = claim_single_instance()
        if instance is None:
            show_message(QMessageBox.Icon.Information, APP_NAME, f"{APP_NAME} is already running.")
            return 0
        app._single_instance_server = instance  # type: ignore[attr-defined]
        ensure_config_next_to_exe()
        loaded = load_user_config()
        if loaded.message:
            show_message(QMessageBox.Icon.Warning, "Configuration", loaded.message)
        manager = ClockManager(app, loaded.config)
        app.aboutToQuit.connect(manager.shutdown)
        app._clock_manager = manager  # type: ignore[attr-defined]
        from PySide6.QtCore import QTimer

        QTimer.singleShot(1500, manager.maybe_check_updates)
        get_logger().info("started")
        return app.exec()
    except Exception as exc:
        report_exception(type(exc), exc, exc.__traceback__, fatal=True)
        return 1
