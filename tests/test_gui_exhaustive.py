"""Window, dialog, and tray behavior.

Qt warnings and error-level log records fail the test. Screenshots are
written with ``grab()`` for the CI artifact.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, Qt, QtMsgType, qInstallMessageHandler
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog

from tests.test_gui import _city, _close_manager, _display, _manager, _mouse, _window
from worldclocks.config import load_config, save_config_immediate
from worldclocks.geometry import rect_is_visible
from worldclocks.manager import ClockManager
from worldclocks.ui.picker import CitySelectionDialog
from worldclocks.ui.settings import SettingsDialog
from worldclocks.ui.windows import OverlayWindow, qt_screens

SHOTS = Path(os.environ.get("WCO_SCREENSHOT_DIR", "artifacts/gui-screenshots"))


def _shot(widget, name: str) -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    image = widget.grab()
    assert not image.isNull()
    assert image.save(str(SHOTS / f"{name}.png"))


def _press(window, local_x, local_y):
    return _mouse(QEvent.Type.MouseButtonPress, local_x, local_y, window.x() + local_x, window.y() + local_y)


@pytest.fixture(autouse=True)
def _fail_on_qt_warnings_and_log_errors():
    warnings: list[str] = []

    def handler(mode, _context, message):
        text = str(message)
        # Offscreen and minimal plugins log these for raise() and size hints. They are not app faults.
        if "This plugin does not support" in text:
            return
        if mode in {QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg}:
            warnings.append(text)

    previous = qInstallMessageHandler(handler)
    records: list[logging.LogRecord] = []

    class _Catch(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            if record.levelno >= logging.ERROR:
                records.append(record)

    catch = _Catch()
    logger = logging.getLogger("worldclocks")
    logger.addHandler(catch)
    yield
    logger.removeHandler(catch)
    qInstallMessageHandler(previous)
    assert warnings == [], warnings
    assert records == [], [record.getMessage() for record in records]


def _cities(count: int, placement: str = "line"):
    zones = ["UTC", "Europe/London", "Asia/Tokyo", "America/New_York", "Europe/Warsaw"]
    return [_city(f"City{index:02d}", zones[index % len(zones)], placement) for index in range(count)]


def test_bar_opens_hides_from_the_tray_and_reopens(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(1))
    manager.tray_available = True
    try:
        window = manager.line_window
        assert window.isVisible()
        _shot(window, "bar-open")
        window.close()
        qapp.processEvents()
        assert not window.isVisible()
        assert not manager.quitting
        manager.show_all()
        qapp.processEvents()
        assert window.isVisible()
        _shot(window, "bar-reopened")
        manager.hide_all()
        assert not window.isVisible()
        manager.show_all()
        assert window.isVisible()
    finally:
        _close_manager(qapp, manager)


def test_escape_closes_settings_and_the_city_dialog(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(2))
    try:
        settings = SettingsDialog(manager.cfg, manager.apply_settings, lambda: None, tray_available=True)
        settings.show()
        qapp.processEvents()
        _shot(settings, "settings")
        QTest.keyClick(settings, Qt.Key.Key_Escape)
        qapp.processEvents()
        assert settings.result() == QDialog.DialogCode.Rejected

        picker = CitySelectionDialog(manager.cfg["cities"])
        picker.show()
        qapp.processEvents()
        _shot(picker, "city-search")
        picker.filter_items("city00")
        qapp.processEvents()
        visible = [row for row in picker.rows if row.isVisible()]
        assert len(visible) == 1
        QTest.keyClick(picker, Qt.Key.Key_Escape)
        qapp.processEvents()
        assert picker.result() == QDialog.DialogCode.Rejected
    finally:
        _close_manager(qapp, manager)


def test_frameless_overlay_refuses_maximize_and_restores_after_minimize(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(1))
    try:
        window = manager.line_window
        before = window.size()
        window.showMaximized()
        qapp.processEvents()
        assert not window.isMaximized()
        assert window.size() == before
        window.showMinimized()
        qapp.processEvents()
        window.showNormal()
        qapp.processEvents()
        assert not window.isMinimized()
        assert window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
        _shot(window, "bar-restored")
    finally:
        _close_manager(qapp, manager)


def test_resize_from_edges_respects_minimum(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(1), window=_window(snap_bottom_right=False, x=40, y=40))
    try:
        window = manager.line_window
        window.resize(220, 80)
        qapp.processEvents()
        start = window.width()
        edge_x = window.width() - 2
        window.mousePressEvent(_press(window, edge_x, window.height() // 2))
        mid_y = window.height() // 2
        moved_x = window.x() + edge_x + 30
        window.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, edge_x + 30, mid_y, moved_x, window.y() + mid_y))
        window.mouseReleaseEvent(
            _mouse(QEvent.Type.MouseButtonRelease, edge_x + 30, mid_y, window.x() + edge_x + 30, window.y() + mid_y)
        )
        assert window.width() > start
        window.resize(window.minimumWidth(), window.minimumHeight())
        qapp.processEvents()
        assert window.width() == window.minimumWidth()
        assert window.height() == window.minimumHeight()
        for card in window.cards:
            assert card.city_label_widget.text()
            assert card.city_label_widget.width() <= card.width() + 1
            assert card.time_label_widget.width() <= card.width() + 1
        _shot(window, "bar-minimum")
    finally:
        _close_manager(qapp, manager)


@pytest.mark.parametrize("count", [1, 5, 20])
def test_cards_do_not_overlap_at_small_and_large_sizes(qapp, tmp_path, monkeypatch, count):
    display = _display()
    display["font_size_city"] = 22
    display["font_size_time"] = 36
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(count), display=display)
    try:
        window = manager.line_window
        window.resize(max(window.minimumWidth(), min(window.maximumWidth(), 900)), max(window.minimumHeight(), 70))
        qapp.processEvents()
        geoms = [card.geometry() for card in window.cards]
        for left, right in zip(geoms, geoms[1:], strict=False):
            assert left.right() <= right.left() + 1
        for card in window.cards:
            assert card.city_label_widget.text()
            assert card.geometry().width() >= card.minimumWidth() - 1
        _shot(window, f"bar-{count}-clocks")
        window.resize(window.minimumWidth(), window.minimumHeight())
        qapp.processEvents()
        geoms = [card.geometry() for card in window.cards]
        for left, right in zip(geoms, geoms[1:], strict=False):
            assert left.right() <= right.left() + 1
    finally:
        _close_manager(qapp, manager)


def test_drag_clamps_negative_coordinates_and_a_lost_monitor(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(1), window=_window(snap_bottom_right=False, x=50, y=50))
    try:
        window = manager.line_window
        window.move(-8000, -8000)
        window.clamp_into_view()
        assert rect_is_visible(window.x(), window.y(), window.width(), window.height(), qt_screens())
        window.move(-8000, -8000)
        manager._fix_screens()
        assert rect_is_visible(window.x(), window.y(), window.width(), window.height(), qt_screens())
        _shot(window, "bar-clamped")
    finally:
        _close_manager(qapp, manager)


def test_switch_layouts_lock_and_click_through_at_runtime(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(2))
    manager.tray_available = True
    try:
        assert manager.line_window is not None
        edited = []
        for index, city in enumerate(manager.cfg["cities"]):
            city = dict(city)
            city["placement"] = "window"
            city["enabled"] = True
            city["order"] = index
            edited.append(city)
        manager.apply_city_edits(edited)
        qapp.processEvents()
        assert manager.line_window is None
        assert len(manager.detached_windows) == 2
        floating = next(iter(manager.detached_windows.values()))
        _shot(floating, "floating")
        floating.showMaximized()
        qapp.processEvents()
        assert not floating.isMaximized()
        manager.set_lock_position(True)
        origin = (floating.x(), floating.y())
        floating.mousePressEvent(_press(floating, 20, 20))
        floating.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, 80, 40, floating.x() + 80, floating.y() + 40))
        floating.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, 80, 40, floating.x() + 80, floating.y() + 40))
        assert (floating.x(), floating.y()) == origin
        manager.set_lock_position(False)
        manager.set_click_through(True)
        assert floating.windowFlags() & Qt.WindowType.WindowTransparentForInput
        manager.set_click_through(False)
        assert not (floating.windowFlags() & Qt.WindowType.WindowTransparentForInput)
        floating.close()
        qapp.processEvents()
        assert len(manager.detached_windows) == 1
    finally:
        _close_manager(qapp, manager)


def test_geometry_survives_restart_and_bad_values_stay_on_screen(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(1), window=_window(snap_bottom_right=False, x=60, y=70))
    try:
        window = manager.line_window
        window.move(60, 70)
        window.save_window_state()
        save_config_immediate(manager.cfg)
    finally:
        _close_manager(qapp, manager)
    restored = ClockManager(qapp, load_config())
    try:
        assert restored.line_window.x() == 60
        assert restored.line_window.y() == 70
    finally:
        _close_manager(qapp, restored)

    broken = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        _cities(1, "window"),
        window=_window(width=None, x=-10**9, y=10**9, scale="nope"),
    )
    try:
        clock = next(iter(broken.detached_windows.values()))
        assert rect_is_visible(clock.x(), clock.y(), clock.width(), clock.height(), qt_screens())
        _shot(clock, "corrupt-geometry")
    finally:
        _close_manager(qapp, broken)


def test_reorder_and_rapid_show_hide_leaves_no_orphan_windows(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(5))
    manager.tray_available = True
    try:
        first = manager.line_cities()[0]["label"]
        from worldclocks.cities import city_key

        manager.shift_line_city(city_key(manager.line_cities()[0]), 1)
        qapp.processEvents()
        assert manager.line_cities()[0]["label"] != first
        assert manager.line_window.isVisible()
        for _ in range(12):
            manager.hide_all()
            manager.show_all()
            qapp.processEvents()
        assert manager.line_window.isVisible()
        assert len(manager.detached_windows) == 0
        overlays = [
            widget for widget in qapp.topLevelWidgets() if isinstance(widget, OverlayWindow) and widget.isVisible()
        ]
        assert overlays == [manager.line_window]
        _shot(manager.line_window, "bar-after-stress")
    finally:
        _close_manager(qapp, manager)
    qapp.processEvents()
    leftovers = [
        widget for widget in qapp.topLevelWidgets() if isinstance(widget, OverlayWindow) and widget.isVisible()
    ]
    assert leftovers == []


def _edge_local(window, edge: str) -> tuple[int, int]:
    width, height = window.width(), window.height()
    local_x = 1 if "l" in edge else (width - 2 if "r" in edge else width // 2)
    local_y = 1 if "t" in edge else (height - 2 if "b" in edge else height // 2)
    return local_x, local_y


@pytest.mark.parametrize("edge", ["l", "r", "t", "b", "tl", "tr", "bl", "br"])
def test_resize_from_every_edge_and_corner(qapp, tmp_path, monkeypatch, edge):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(1), window=_window(snap_bottom_right=False, x=120, y=120))
    try:
        window = manager.line_window
        window.resize(220, 100)
        window.move(120, 120)
        qapp.processEvents()
        start = window.geometry()
        local_x, local_y = _edge_local(window, edge)
        grow_x = -28 if "l" in edge else (28 if "r" in edge else 0)
        grow_y = -28 if "t" in edge else (28 if "b" in edge else 0)
        window.mousePressEvent(_press(window, local_x, local_y))
        window.mouseMoveEvent(
            _mouse(
                QEvent.Type.MouseMove,
                local_x + grow_x,
                local_y + grow_y,
                window.x() + local_x + grow_x,
                window.y() + local_y + grow_y,
            )
        )
        window.mouseReleaseEvent(
            _mouse(
                QEvent.Type.MouseButtonRelease,
                local_x + grow_x,
                local_y + grow_y,
                window.x() + local_x + grow_x,
                window.y() + local_y + grow_y,
            )
        )
        if "r" in edge or "l" in edge:
            assert window.width() > start.width()
        if "b" in edge or "t" in edge:
            assert window.height() > start.height()
        assert window.width() <= window.maximumWidth()
        assert window.height() <= window.maximumHeight()
        assert window.width() >= window.minimumWidth()
        assert window.height() >= window.minimumHeight()
        _shot(window, f"resize-{edge}")
    finally:
        _close_manager(qapp, manager)


def test_resize_cannot_pass_the_minimum(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(1), window=_window(snap_bottom_right=False, x=80, y=80))
    try:
        window = manager.line_window
        window.resize(240, 120)
        qapp.processEvents()
        local_x, local_y = window.width() - 2, window.height() // 2
        shrunk_x = window.x() + local_x - 400
        window.mousePressEvent(_press(window, local_x, local_y))
        window.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, local_x - 400, local_y, shrunk_x, window.y() + local_y))
        window.mouseReleaseEvent(
            _mouse(QEvent.Type.MouseButtonRelease, local_x - 400, local_y, shrunk_x, window.y() + local_y)
        )
        assert window.width() == window.minimumWidth()
    finally:
        _close_manager(qapp, manager)


def test_tray_menu_hides_and_shows_and_close_without_tray_requests_quit(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(1))
    manager.tray_available = True
    try:
        assert manager.tray_menu.parent() is manager.owner
        actions = {action.text(): action for action in manager.tray_menu.actions() if action.text()}
        assert {"Show all clocks", "Hide all clocks", "Exit"} <= set(actions)
        actions["Hide all clocks"].trigger()
        qapp.processEvents()
        assert not manager.line_window.isVisible()
        actions["Show all clocks"].trigger()
        qapp.processEvents()
        assert manager.line_window.isVisible()
        _shot(manager.line_window, "tray-shown")
        manager.tray_available = False
        requested: list[bool] = []
        manager.exit_requested = lambda: requested.append(True)  # type: ignore[method-assign]
        manager.line_window.close()
        qapp.processEvents()
        assert requested == [True]
    finally:
        _close_manager(qapp, manager)


def test_add_and_remove_clocks_while_the_bar_is_open(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, _cities(2))
    manager.tray_available = True
    try:
        kept = [dict(city) for city in manager.cfg["cities"]]
        added = _city("City99", "UTC", "line")
        manager.apply_city_edits([*kept, added])
        qapp.processEvents()
        assert manager.line_window is not None
        assert len(manager.line_window.cards) == 3
        manager.apply_city_edits(kept[:1])
        qapp.processEvents()
        assert len(manager.line_window.cards) == 1
        assert manager.line_window.isVisible()
        geoms = [card.geometry() for card in manager.line_window.cards]
        for left, right in zip(geoms, geoms[1:], strict=False):
            assert left.right() <= right.left() + 1
        _shot(manager.line_window, "bar-after-edit")
    finally:
        _close_manager(qapp, manager)


def test_scale_factors_do_not_crash(tmp_path):
    code = """
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QLabel
app = QApplication([])
label = QLabel("14:05")
label.resize(120, 40)
label.show()
ratio = app.devicePixelRatio()
print(f"{ratio:.2f}")
app.quit()
"""
    for factor in ("1", "1.5", "2"):
        env = os.environ.copy()
        env["QT_SCALE_FACTOR"] = factor
        env["QT_QPA_PLATFORM"] = "offscreen"
        env.pop("QT_SCREEN_SCALE_FACTORS", None)
        run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, check=False)
        assert run.returncode == 0, run.stderr
        reported = float(run.stdout.strip())
        assert abs(reported - float(factor)) < 0.05
