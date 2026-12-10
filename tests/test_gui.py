import json
import uuid
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QDialog, QMenu, QSystemTrayIcon

from worldclocks.autostart import AUTOSTART_ACTION_TEXT, AutostartController, MemoryAutostartStore
from worldclocks.cities import city_key
from worldclocks.config import PLACEMENT_OFF, load_config, normalize_config, save_config_immediate
from worldclocks.geometry import rect_is_visible
from worldclocks.instance import SINGLE_INSTANCE_NAME, QLocalServer, claim_single_instance
from worldclocks.manager import ClockManager
from worldclocks.ui.cards import TimeCard
from worldclocks.ui.picker import CitySelectionDialog
from worldclocks.ui.windows import qt_screens


def _display():
    return {
        "show_seconds": False,
        "use_24h": True,
        "font_size_city": 11,
        "font_size_time": 20,
        "theme": "black",
        "show_date": False,
        "show_utc_offset": False,
        "show_difference": False,
        "show_day_night": False,
        "show_dst_notice": False,
        "font_family": "Segoe UI",
    }


def _window(**overrides):
    data = {
        "x": None,
        "y": None,
        "width": 380,
        "height": 44,
        "opacity": 0.82,
        "always_on_top": True,
        "snap_bottom_right": True,
        "scale": 1.0,
        "click_through": False,
        "lock_position": False,
    }
    data.update(overrides)
    return data


def _city(label, timezone, placement, **extra):
    city = {
        "label": label,
        "timezone": timezone,
        "placement": placement,
        "enabled": placement != "off",
    }
    city.update(extra)
    return city


def _write_config(tmp_path, monkeypatch, cfg):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    monkeypatch.setattr("worldclocks.config.config_path", lambda: str(path))
    monkeypatch.setattr("worldclocks.paths.config_path", lambda: str(path))
    return path


def _manager(qapp, tmp_path, monkeypatch, cities, window=None, autostart=None, display=None):
    cfg = normalize_config({"window": window or _window(), "display": display or _display(), "cities": cities})
    _write_config(tmp_path, monkeypatch, cfg)
    return ClockManager(qapp, normalize_config(load_config()), autostart=autostart)


def _close_manager(qapp, manager):
    manager.shutdown()
    if manager.line_window is not None:
        manager.line_window.deleteLater()
        manager.line_window = None
    for window in list(manager.detached_windows.values()):
        window.deleteLater()
    manager.detached_windows.clear()
    manager.owner.deleteLater()
    qapp.processEvents()


def _mouse(kind, local_x, local_y, global_x, global_y):
    local = QPointF(local_x, local_y)
    remote = QPointF(global_x, global_y)
    return QMouseEvent(
        kind,
        local,
        remote,
        remote,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )


def test_startup_keeps_snap_and_places_the_line_in_the_corner(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, [_city("Tokyo", "Asia/Tokyo", "line")])
    try:
        window = manager.line_window
        assert window is not None
        assert manager.cfg["window"]["snap_bottom_right"] is True
        geo = window.current_screen_geometry()
        assert abs(window.x() - (geo.right() - window.width() - 14)) <= 2
        assert abs(window.y() - (geo.bottom() - window.height() - 14)) <= 2
        assert window.cards[0].current_time_text not in {"--:--", "TZ ERR", "ERR"}
        assert manager.timer.isSingleShot()
        assert 50 <= manager.timer.interval() <= 60_000
    finally:
        _close_manager(qapp, manager)


def test_saved_position_is_restored_and_offscreen_position_snaps_back(qapp, tmp_path, monkeypatch):
    restored = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        [_city("London", "Europe/London", "line")],
        window=_window(x=30, y=40, snap_bottom_right=False),
    )
    try:
        assert restored.line_window.x() == 30
        assert restored.line_window.y() == 40
        assert restored.cfg["window"]["snap_bottom_right"] is False
    finally:
        _close_manager(qapp, restored)

    snapped = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        [_city("London", "Europe/London", "window")],
        window=_window(),
    )
    try:
        detached = next(iter(snapped.detached_windows.values()))
        detached.window_cfg["x"] = 50000
        detached.window_cfg["y"] = 50000
        detached.window_cfg["snap_bottom_right"] = False
        detached.apply_initial_geometry()
        assert detached.window_cfg["snap_bottom_right"] is True
        geo = detached.current_screen_geometry()
        assert detached.x() < geo.right()
        assert detached.y() < geo.bottom()
        assert detached.x() >= geo.left() - 2
    finally:
        _close_manager(qapp, snapped)


def test_late_cities_are_not_placed_off_the_screen(qapp, tmp_path, monkeypatch):
    cities = [_city("Suva", "Pacific/Fiji", "window"), _city("Chatham", "Pacific/Chatham", "window")]
    for index, city in enumerate(cities):
        city["order"] = 100 + index
        city["window"] = {"offset_index": 104, "snap_bottom_right": True, "x": None, "y": None}
    manager = _manager(qapp, tmp_path, monkeypatch, cities)
    try:
        screens = qt_screens()
        assert len(manager.detached_windows) == 2
        for window in manager.detached_windows.values():
            assert rect_is_visible(window.x(), window.y(), window.width(), window.height(), screens)
            assert window.x() > -500
            assert window.y() > -500
    finally:
        _close_manager(qapp, manager)


def test_dragging_clears_snap_and_scroll_scales_the_window(qapp, tmp_path, monkeypatch):
    manager = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        [_city("Tokyo", "Asia/Tokyo", "line"), _city("London", "Europe/London", "line")],
    )
    try:
        window = manager.line_window
        origin_x = window.x()
        origin_y = window.y()
        window.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, 30, 24, origin_x + 30, origin_y + 24))
        window.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, 70, 40, origin_x + 70, origin_y + 40))
        window.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, 70, 40, origin_x + 70, origin_y + 40))
        assert manager.cfg["window"]["snap_bottom_right"] is False
        assert window.x() != origin_x or window.y() != origin_y

        old_width = window.width()
        old_height = window.height()
        old_font = window.cards[0].time_label_widget.font().pointSize()
        window.scale_by(1.0)
        assert manager.cfg["window"]["scale"] == 2.0
        assert window.width() > old_width
        assert window.height() > old_height
        assert window.cards[0].time_label_widget.font().pointSize() >= old_font
    finally:
        _close_manager(qapp, manager)


def test_lock_ignores_drag_and_click_through_sets_the_flag(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, [_city("Tokyo", "Asia/Tokyo", "line")])
    try:
        window = manager.line_window
        manager.set_lock_position(True)
        origin = (window.x(), window.y())
        window.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, 4, 4, origin[0] + 4, origin[1] + 4))
        window.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, 80, 40, origin[0] + 80, origin[1] + 40))
        window.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, 80, 40, origin[0] + 80, origin[1] + 40))
        assert (window.x(), window.y()) == origin
        assert window.size_grip.isHidden()

        manager.tray_available = True
        manager.set_click_through(True)
        flags = window.windowFlags()
        assert flags & Qt.WindowType.WindowTransparentForInput
        manager.tray_available = False
        manager.set_click_through(True)
        assert manager.cfg["window"]["click_through"] is False
    finally:
        _close_manager(qapp, manager)


def test_losing_activation_does_not_raise_the_overlay(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, [_city("Tokyo", "Asia/Tokyo", "line")])
    try:
        window = manager.line_window
        calls = []
        original = window.raise_

        def _wrapped(*args, **kwargs):
            calls.append("raise")
            return original(*args, **kwargs)

        window.raise_ = _wrapped
        window.event(QEvent(QEvent.Type.WindowDeactivate))
        window.event(QEvent(QEvent.Type.ActivationChange))
        qapp.processEvents()
        assert calls == []
    finally:
        _close_manager(qapp, manager)


def test_all_clocks_can_be_turned_off_and_the_choice_survives_reload(qapp, tmp_path, monkeypatch):
    cities = [_city("Tokyo", "Asia/Tokyo", "line"), _city("Paris", "Europe/Paris", "window")]
    manager = _manager(qapp, tmp_path, monkeypatch, cities)
    try:
        edited = []
        for index, city in enumerate(manager.cfg["cities"]):
            city = dict(city)
            city["placement"] = PLACEMENT_OFF
            city["enabled"] = False
            city["order"] = index
            edited.append(city)
        manager.apply_city_edits(edited)
        assert manager.line_window is None
        assert manager.detached_windows == {}
        save_config_immediate(manager.cfg)
        reloaded = load_config()
        assert all(city["enabled"] is False for city in reloaded["cities"])
    finally:
        _close_manager(qapp, manager)


def test_city_dialog_filters_aliases_and_apply_closes(qapp):
    cities = json.loads(Path("config.json").read_text(encoding="utf-8"))["cities"]
    applied = []
    dialog = CitySelectionDialog(cities, on_apply=applied.append)
    dialog.show()
    qapp.processEvents()
    try:
        dialog.filter_items("sao")
        qapp.processEvents()
        visible = [row.city["label"] for row in dialog.rows if row.isVisible()]
        assert any("Paulo" in label or "São" in label for label in visible)

        dialog.filter_items("warszawa")
        qapp.processEvents()
        visible = [row.city["label"] for row in dialog.rows if row.isVisible()]
        assert visible == ["Warsaw"]

        dialog.filter_items("shanghai")
        qapp.processEvents()
        visible = sorted(row.city["label"] for row in dialog.rows if row.isVisible())
        assert visible == ["Beijing", "Shanghai"]

        dialog.filter_items("")
        assert sum(1 for row in dialog.rows if row.isVisible()) == 105

        warsaw = next(row for row in dialog.rows if row.city["label"] == "Warsaw")
        warsaw.custom.setText("Dom")
        before = dialog.rows.index(warsaw)
        dialog.move_row(warsaw, -1)
        assert dialog.rows.index(warsaw) == before - 1
        dialog.apply_selection()
        assert dialog.result() == QDialog.DialogCode.Accepted
        assert applied
        match = next(city for city in applied[0] if city["label"] == "Warsaw")
        assert match["custom_label"] == "Dom"
    finally:
        dialog.close()


def test_custom_label_and_reorder_show_on_the_strip(qapp, tmp_path, monkeypatch):
    manager = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        [
            _city("Tokyo", "Asia/Tokyo", "line", custom_label="Home"),
            _city("London", "Europe/London", "line"),
        ],
    )
    try:
        assert manager.line_window.cards[0].city_label_widget.text().startswith("HOME")
        manager.shift_line_city(city_key(manager.line_cities()[0]), 1)
        assert manager.line_cities()[0]["label"] == "London"
        assert manager.line_window.cards[0].city["label"] == "London"
        card = manager.line_window.cards[1]
        card.handle_pressed(_mouse(QEvent.Type.MouseButtonPress, 1, 1, 10, 10))
        release = _mouse(QEvent.Type.MouseButtonRelease, 1, 1, 10 - card.width() * 2, 10)
        card.handle_released(release)
        qapp.processEvents()
        assert manager.line_cities()[0]["label"] == "Tokyo"
    finally:
        _close_manager(qapp, manager)


def test_invalid_time_zone_is_shown_on_the_card(qapp):
    card = TimeCard({"label": "Nowhere", "timezone": "Not/AZone"}, _display(), 1.0, 0.82)
    card.resize(160, 80)
    card.refresh_time()
    assert card.current_time_text == "TZ ERR"
    card.deleteLater()
    qapp.processEvents()


def test_bad_config_still_starts(qapp, tmp_path, monkeypatch):
    manager = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        [_city("Tokyo", "Asia/Tokyo", "line")],
        window=_window(scale="abc", width=None, opacity="nope"),
    )
    try:
        assert manager.line_window is not None
        assert manager.cfg["window"]["scale"] == 1.0
        assert manager.cfg["window"]["opacity"] == 0.82
        assert manager.line_window.cards[0].current_time_text not in {"--:--", "ERR", "TZ ERR"}
    finally:
        _close_manager(qapp, manager)


def test_tray_menu_has_a_parent_and_checks_availability(qapp, tmp_path, monkeypatch):
    store = MemoryAutostartStore()
    command = r'"D:\dist\WorldClockOverlay.exe"'
    controller = AutostartController(store, command, supported=True)
    manager = _manager(
        qapp,
        tmp_path,
        monkeypatch,
        [_city("Tokyo", "Asia/Tokyo", "line")],
        autostart=controller,
    )
    try:
        menu = manager.tray.contextMenu()
        assert isinstance(menu, QMenu)
        assert menu.parent() is not None
        assert isinstance(manager.tray_available, bool)
        assert QSystemTrayIcon.isSystemTrayAvailable() in {True, False}
        action = next(item for item in menu.actions() if item.text() == AUTOSTART_ACTION_TEXT)
        action.trigger()
        qapp.processEvents()
        assert store.read() == command
        action.trigger()
        qapp.processEvents()
        assert store.read() is None
        assert any(item.text() == "Show all clocks" for item in menu.actions())
        assert any(item.text() == "Add or remove clocks..." for item in menu.actions())
        assert any(item.text() == "Settings..." for item in menu.actions())
    finally:
        _close_manager(qapp, manager)


def test_settings_round_trip_changes_opacity_and_theme(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, [_city("Tokyo", "Asia/Tokyo", "line")])
    try:
        from worldclocks.ui.settings import SettingsDialog

        dialog = SettingsDialog(manager.cfg, manager.apply_settings, lambda: None, tray_available=True)
        dialog.opacity.setValue(40)
        dialog.theme.setCurrentIndex(dialog.theme.findData("light"))
        dialog.show_difference.setChecked(True)
        dialog._accept()
        assert dialog.result() == QDialog.DialogCode.Accepted
        assert manager.cfg["window"]["opacity"] == 0.4
        assert manager.cfg["display"]["theme"] == "white"
        assert manager.cfg["display"]["show_difference"] is True
        text = manager.line_window.cards[0].meta_label_widget.text()
        assert text.startswith("+") or text.startswith("-")
    finally:
        _close_manager(qapp, manager)


def test_clamp_pulls_a_window_back_after_it_is_moved_offscreen(qapp, tmp_path, monkeypatch):
    manager = _manager(qapp, tmp_path, monkeypatch, [_city("Tokyo", "Asia/Tokyo", "line")])
    try:
        window = manager.line_window
        window.move(80_000, 80_000)
        window.clamp_into_view()
        screens = qt_screens()
        assert rect_is_visible(window.x(), window.y(), window.width(), window.height(), screens)
    finally:
        _close_manager(qapp, manager)


def test_second_instance_is_rejected_and_a_fresh_name_can_be_claimed(qapp):
    name = f"{SINGLE_INSTANCE_NAME}-test-{uuid.uuid4().hex}"
    first = claim_single_instance(name)
    try:
        assert first is not None
        assert claim_single_instance(name) is None
    finally:
        if first is not None:
            first.close()
        QLocalServer.removeServer(name)
    again = claim_single_instance(name)
    assert again is not None
    again.close()
    QLocalServer.removeServer(name)
    qapp.processEvents()
