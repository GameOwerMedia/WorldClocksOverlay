"""Per-window open, close, drag, resize limits, a second monitor, and DPI.

These cases sit beside ``test_gui_exhaustive``. Each one grabs the window it
leaves on screen. A Qt warning fails the test from the shared fixture.
"""

from __future__ import annotations

import os
import subprocess
import sys

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QSystemTrayIcon

from tests.test_gui import _close_manager, _manager, _mouse, _window
from tests.test_gui_exhaustive import _cities, _press, _shot
from worldclocks.config import load_config, save_config_immediate
from worldclocks.geometry import ScreenRect, rect_is_visible
from worldclocks.manager import ClockManager
from worldclocks.ui.picker import CitySelectionDialog
from worldclocks.ui.settings import SettingsDialog
from worldclocks.ui.windows import OverlayWindow

EDGES = ("l", "r", "t", "b", "tl", "tr", "bl", "br")


def _edge_local(window, edge: str) -> tuple[int, int]:
    width, height = window.width(), window.height()
    local_x = 1 if "l" in edge else (width - 2 if "r" in edge else width // 2)
    local_y = 1 if "t" in edge else (height - 2 if "b" in edge else height // 2)
    return local_x, local_y


def _grow(window, edge: str, amount: int = 24) -> None:
    local_x, local_y = _edge_local(window, edge)
    grow_x = -amount if "l" in edge else (amount if "r" in edge else 0)
    grow_y = -amount if "t" in edge else (amount if "b" in edge else 0)
    target_x = window.x() + local_x + grow_x
    target_y = window.y() + local_y + grow_y
    window.mousePressEvent(_press(window, local_x, local_y))
    window.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, local_x + grow_x, local_y + grow_y, target_x, target_y))
    window.mouseReleaseEvent(
        _mouse(QEvent.Type.MouseButtonRelease, local_x + grow_x, local_y + grow_y, target_x, target_y)
    )


def _drag_to(window, global_x: int, global_y: int) -> None:
    local_x, local_y = 40, 24
    window.mousePressEvent(_press(window, local_x, local_y))
    window.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, local_x, local_y, global_x, global_y))
    window.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, local_x, local_y, global_x, global_y))


def _labels_fit(card) -> None:
    assert card.city_label_widget.text()
    assert card.time_label_widget.text()
    assert card.city_label_widget.geometry().right() <= card.width() + 1
    assert card.time_label_widget.geometry().bottom() <= card.height() + 1


def test_settings_and_city_search_open_close_and_reopen(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(3))
    try:
        for _cycle in range(3):
            settings = SettingsDialog(manager.cfg, manager.apply_settings, lambda: None, tray_available=True)
            settings.show()
            qapp.processEvents()
            _shot(settings, "settings-open")
            assert settings.width() >= settings.minimumWidth()
            assert settings.height() >= settings.minimumHeight()
            QTest.keyClick(settings, Qt.Key.Key_Escape)
            qapp.processEvents()
            assert not settings.isVisible()
            assert settings.result() == QDialog.DialogCode.Rejected

            settings = SettingsDialog(manager.cfg, manager.apply_settings, lambda: None, tray_available=True)
            settings.show()
            qapp.processEvents()
            settings.close()
            qapp.processEvents()
            assert not settings.isVisible()
            assert settings.result() == QDialog.DialogCode.Rejected

            picker = CitySelectionDialog(manager.cfg["cities"])
            picker.show()
            qapp.processEvents()
            picker.resize(picker.minimumWidth(), picker.minimumHeight())
            qapp.processEvents()
            _shot(picker, "city-search-minimum")
            for row in picker.rows:
                if not row.isVisible():
                    continue
                assert row.combo.geometry().right() <= row.width() + 1
                assert row.custom.geometry().right() <= row.width() + 1
            QTest.keyClick(picker, Qt.Key.Key_Escape)
            qapp.processEvents()
            assert picker.result() == QDialog.DialogCode.Rejected

            picker = CitySelectionDialog(manager.cfg["cities"])
            picker.show()
            qapp.processEvents()
            picker.close()
            qapp.processEvents()
            assert not picker.isVisible()
            assert picker.result() == QDialog.DialogCode.Rejected
    finally:
        _close_manager(qapp, manager)


def test_floating_clock_lifecycle_resize_and_lock(qapp, tmp_path, monkeypatch):
    manager = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        _cities(1, "window"),
        window=_window(snap_bottom_right=False, x=80, y=80),
    )
    manager.tray_available = True
    try:
        clock = next(iter(manager.detached_windows.values()))
        assert clock.isVisible()
        _shot(clock, "floating-open")
        before = clock.size()
        clock.showMaximized()
        clock.setWindowState(Qt.WindowState.WindowMaximized)
        qapp.processEvents()
        assert not clock.isMaximized()
        assert clock.size() == before

        clock.showMinimized()
        qapp.processEvents()
        assert clock.isMinimized()
        clock.showNormal()
        qapp.processEvents()
        assert not clock.isMinimized()
        assert clock.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
        _shot(clock, "floating-restored")

        for edge in EDGES:
            clock.resize(200, 110)
            clock.move(120, 120)
            qapp.processEvents()
            start = clock.geometry()
            _grow(clock, edge)
            if "r" in edge or "l" in edge:
                assert clock.width() > start.width()
            if "b" in edge or "t" in edge:
                assert clock.height() > start.height()
            assert clock.minimumWidth() <= clock.width() <= clock.maximumWidth()
            assert clock.minimumHeight() <= clock.height() <= clock.maximumHeight()
        _labels_fit(clock.card)
        _shot(clock, "floating-resized")

        clock.resize(clock.maximumWidth(), clock.height())
        qapp.processEvents()
        capped = clock.width()
        _grow(clock, "r", 80)
        assert clock.width() == capped

        clock.resize(220, 120)
        clock.move(100, 100)
        origin = (clock.x(), clock.y())
        _drag_to(clock, clock.x() + 70, clock.y() + 36)
        assert (clock.x(), clock.y()) != origin
        assert clock.window_cfg["snap_bottom_right"] is False

        assert clock.size_grip.isVisible()
        manager.set_lock_position(True)
        qapp.processEvents()
        assert not clock.size_grip.isVisible()
        locked_at = (clock.x(), clock.y(), clock.width())
        _drag_to(clock, clock.x() + 90, clock.y() + 40)
        _grow(clock, "r")
        assert (clock.x(), clock.y(), clock.width()) == locked_at
        manager.set_lock_position(False)

        manager.tray_available = False
        manager.set_click_through(True)
        assert not clock.windowFlags() & Qt.WindowType.WindowTransparentForInput
        manager.tray_available = True
        manager.set_click_through(True)
        qapp.processEvents()
        assert clock.windowFlags() & Qt.WindowType.WindowTransparentForInput
        manager.set_click_through(False)

        clock.close()
        qapp.processEvents()
        assert len(manager.detached_windows) == 0
        edited = []
        for index, city in enumerate(manager.cfg["cities"]):
            city = dict(city)
            city["placement"] = "window"
            city["enabled"] = True
            city["order"] = index
            edited.append(city)
        manager.apply_city_edits(edited)
        qapp.processEvents()
        assert len(manager.detached_windows) == 1
        assert next(iter(manager.detached_windows.values())).isVisible()
    finally:
        _close_manager(qapp, manager)


def test_bar_drag_clamps_and_a_removed_monitor_pulls_it_back(qapp, tmp_path, monkeypatch):
    left = ScreenRect(-1920, 0, 1920, 1080)
    primary = ScreenRect(0, 0, 1280, 720)
    screens = [left, primary]
    monkeypatch.setattr("worldclocks.ui.windows.qt_screens", lambda: list(screens))
    manager = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        _cities(1),
        window=_window(snap_bottom_right=False, x=-1700, y=48, width=320, height=80),
    )
    try:
        window = manager.line_window
        assert window.x() < 0
        assert rect_is_visible(window.x(), window.y(), window.width(), window.height(), screens)
        _shot(window, "bar-on-left-monitor")

        origin = (window.x(), window.y())
        _drag_to(window, window.x() + 80, window.y() + 30)
        assert (window.x(), window.y()) != origin
        assert manager.cfg["window"]["snap_bottom_right"] is False
        assert rect_is_visible(window.x(), window.y(), window.width(), window.height(), screens)

        _drag_to(window, -9000, -9000)
        assert rect_is_visible(window.x(), window.y(), window.width(), window.height(), screens)

        window.move(-1700, 48)
        screens.remove(left)
        manager._fix_screens()
        assert rect_is_visible(window.x(), window.y(), window.width(), window.height(), screens)
        assert window.x() >= 0
        _shot(window, "bar-after-monitor-removed")
    finally:
        _close_manager(qapp, manager)


def test_detached_geometry_survives_restart(qapp, tmp_path, monkeypatch):
    manager = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        _cities(1, "window"),
        window=_window(snap_bottom_right=False),
    )
    try:
        clock = next(iter(manager.detached_windows.values()))
        clock.clear_snap()
        clock.move(88, 96)
        clock.resize(210, 130)
        clock.save_window_state()
        save_config_immediate(manager.cfg)
    finally:
        _close_manager(qapp, manager)
    restored = ClockManager(qapp, load_config())
    try:
        clock = next(iter(restored.detached_windows.values()))
        assert clock.x() == 88
        assert clock.y() == 96
        assert clock.width() == 210
        assert clock.height() == 130
        _shot(clock, "floating-restored-geometry")
    finally:
        _close_manager(qapp, restored)


def test_corrupt_line_geometry_stays_on_screen(qapp, tmp_path, monkeypatch):
    manager = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        _cities(1),
        window=_window(width=None, height=-5, x=-(10**9), y=10**9, scale="nope"),
    )
    try:
        window = manager.line_window
        from worldclocks.ui.windows import qt_screens

        assert rect_is_visible(window.x(), window.y(), window.width(), window.height(), qt_screens())
        assert window.width() >= window.minimumWidth()
        assert window.height() >= window.minimumHeight()
        _labels_fit(window.cards[0])
        _shot(window, "bar-corrupt-geometry")
    finally:
        _close_manager(qapp, manager)


def test_tray_click_toggles_visibility_and_exit_quits(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(2))
    manager.tray_available = True
    quit_calls: list[str] = []
    monkeypatch.setattr(manager.app, "quit", lambda: quit_calls.append("quit"))
    try:
        window = manager.line_window
        assert window.isVisible()
        manager.on_tray_activated(QSystemTrayIcon.ActivationReason.Trigger)
        qapp.processEvents()
        assert not window.isVisible()
        manager.on_tray_activated(QSystemTrayIcon.ActivationReason.DoubleClick)
        qapp.processEvents()
        assert window.isVisible()
        _shot(window, "bar-after-tray-click")

        window.close()
        qapp.processEvents()
        assert not window.isVisible()
        assert quit_calls == []
        assert not manager.quitting
        manager.show_all()

        exit_action = next(action for action in manager.tray_menu.actions() if action.text() == "Exit")
        exit_action.trigger()
        qapp.processEvents()
        assert quit_calls == ["quit"]
        assert manager.quitting
    finally:
        _close_manager(qapp, manager)


def test_rapid_open_close_of_dialogs_and_layouts_leaves_no_orphans(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(4))
    manager.tray_available = True
    try:
        for cycle in range(10):
            settings = SettingsDialog(manager.cfg, manager.apply_settings, lambda: None, tray_available=True)
            settings.show()
            settings.close()
            picker = CitySelectionDialog(manager.cfg["cities"])
            picker.show()
            picker.close()
            manager.hide_all()
            manager.show_all()
            if cycle % 2 == 0:
                edited = [dict(city, placement="window", enabled=True) for city in manager.cfg["cities"]]
            else:
                edited = [dict(city, placement="line", enabled=True) for city in manager.cfg["cities"]]
            manager.apply_city_edits(edited)
            qapp.processEvents()
        visible = [
            widget for widget in qapp.topLevelWidgets() if isinstance(widget, OverlayWindow) and widget.isVisible()
        ]
        assert visible
        assert len(visible) == len({id(widget) for widget in visible})
        _shot(visible[0], "after-layout-stress")
    finally:
        _close_manager(qapp, manager)
    qapp.processEvents()
    leftovers = [
        widget for widget in qapp.topLevelWidgets() if isinstance(widget, OverlayWindow) and widget.isVisible()
    ]
    assert leftovers == []


@pytest.mark.parametrize("factor", ["1", "1.5", "2"])
def test_running_app_follows_qt_scale_factor(tmp_path, factor):
    script = """
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication([])
from pathlib import Path
import worldclocks.config as config_mod
from worldclocks.config import normalize_config
from worldclocks.manager import ClockManager
config_mod.config_path = lambda: str(Path(sys.argv[1]))
cfg = normalize_config({
    "window": {"snap_bottom_right": False, "x": 30, "y": 30, "width": 280, "height": 70, "scale": 1.0},
    "cities": [{"label": "UTC", "timezone": "UTC", "placement": "line", "enabled": True}],
})
manager = ClockManager(app, cfg)
window = manager.line_window
print(f"{app.devicePixelRatio():.2f} {window.devicePixelRatio():.2f} {window.width()}")
manager.shutdown()
"""
    env = os.environ.copy()
    env["QT_SCALE_FACTOR"] = factor
    env["QT_QPA_PLATFORM"] = "offscreen"
    env.pop("QT_SCREEN_SCALE_FACTORS", None)
    run = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path / f"dpi-{factor}.json")],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    app_ratio, window_ratio, width = run.stdout.split()
    assert abs(float(app_ratio) - float(factor)) < 0.05
    assert abs(float(window_ratio) - float(factor)) < 0.05
    assert int(width) > 0
