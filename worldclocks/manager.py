"""Owns the clocks, the tray, the timer, and clean shutdown."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction, QGuiApplication
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon, QWidget

from worldclocks import __version__
from worldclocks.autostart import (
    AUTOSTART_ACTION_TEXT,
    AutostartController,
    default_autostart_controller,
)
from worldclocks.cities import apply_line_sequence, city_key, ordered_cities, shifted_keys
from worldclocks.config import (
    APP_NAME,
    PLACEMENT_LINE,
    PLACEMENT_OFF,
    PLACEMENT_WINDOW,
    load_user_config,
    normalize_config,
    save_config,
    save_config_immediate,
)
from worldclocks.hotkey import HotkeyManager
from worldclocks.logging_setup import get_logger
from worldclocks.timefmt import milliseconds_until_next_tick
from worldclocks.ui.icon import clock_icon
from worldclocks.ui.messages import show_message
from worldclocks.ui.picker import CitySelectionDialog
from worldclocks.ui.settings import SettingsDialog
from worldclocks.ui.windows import LineClockWindow, SingleClockWindow
from worldclocks.updates import schedule_version_check


class ClockManager:
    def __init__(self, app: QApplication, cfg: dict, autostart: AutostartController | None = None):
        self.app = app
        self.cfg = cfg
        self.autostart = autostart or default_autostart_controller()
        self.quitting = False
        self._shut_down = False
        self.line_window: LineClockWindow | None = None
        self.detached_windows: dict[str, SingleClockWindow] = {}
        self.tray_autostart_action: QAction | None = None
        self._version_bridges: list[object] = []

        self.owner = QWidget()
        self.owner.setObjectName("worldclocksOwner")
        self.owner.hide()

        self.timer = QTimer(self.owner)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._on_tick)
        self._screen_timer = QTimer(self.owner)
        self._screen_timer.setSingleShot(True)
        self._screen_timer.setInterval(200)
        self._screen_timer.timeout.connect(self._fix_screens)
        application = QGuiApplication.instance()
        if application is not None:
            application.screenAdded.connect(self._schedule_screen_fix)
            application.screenRemoved.connect(self._schedule_screen_fix)

        self.hotkeys = HotkeyManager(self.toggle_visibility)
        self.tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        if self.cfg["window"].get("click_through") and not self.tray_available:
            self.cfg["window"]["click_through"] = False
            get_logger().warning("click-through was turned off because the system tray is unavailable")

        self.tray = QSystemTrayIcon(self.owner)
        self.tray.setIcon(clock_icon())
        self.tray.setToolTip(APP_NAME)
        self.tray_menu = self._build_tray_menu()
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self.on_tray_activated)
        if self.tray_available:
            self.tray.show()
        else:
            get_logger().warning("system tray is not available; use a clock menu to exit")

        self.sync_windows()
        self._apply_hotkey(report=False)
        self.schedule_tick()

    def line_cities(self) -> list[dict]:
        return [
            city
            for city in ordered_cities(self.cfg.get("cities", []))
            if city.get("enabled") and city.get("placement") == PLACEMENT_LINE
        ]

    def detached_cities(self) -> list[dict]:
        return [
            city
            for city in ordered_cities(self.cfg.get("cities", []))
            if city.get("enabled") and city.get("placement") == PLACEMENT_WINDOW
        ]

    def schedule_tick(self) -> None:
        if self.quitting:
            return
        show_seconds = bool(self.cfg["display"].get("show_seconds", False))
        self.timer.start(milliseconds_until_next_tick(show_seconds))

    def _on_tick(self) -> None:
        if self.quitting:
            return
        self.refresh_times()
        self.schedule_tick()

    def refresh_times(self) -> None:
        if self.line_window is not None:
            self.line_window.refresh_times()
        for window in self.detached_windows.values():
            window.card.refresh_time()

    def _schedule_screen_fix(self, *_args) -> None:
        if not self.quitting:
            self._screen_timer.start(200)

    def _fix_screens(self) -> None:
        if self.quitting:
            return
        for window in self._live_windows():
            if window.isVisible():
                window.clamp_into_view(save_state=True)

    def _live_windows(self) -> list:
        windows = []
        if self.line_window is not None:
            windows.append(self.line_window)
        windows.extend(self.detached_windows.values())
        return windows

    def _build_tray_menu(self) -> QMenu:
        menu = QMenu(self.owner)
        show_all = QAction("Show all clocks", self.owner)
        show_all.triggered.connect(self.show_all)
        hide_all = QAction("Hide all clocks", self.owner)
        hide_all.triggered.connect(self.hide_all)
        manage = QAction("Add or remove clocks...", self.owner)
        manage.triggered.connect(self.select_cities)
        settings = QAction("Settings...", self.owner)
        settings.triggered.connect(self.open_settings)
        reload_action = QAction("Reload config", self.owner)
        reload_action.triggered.connect(self.reload_config)
        exit_action = QAction("Exit", self.owner)
        exit_action.triggered.connect(self.exit_requested)
        self.tray_autostart_action = self._make_autostart_action(menu)
        self.tray_click_through = QAction("Click-through", self.owner)
        self.tray_click_through.setCheckable(True)
        self.tray_click_through.triggered.connect(self._on_click_through)
        self.tray_lock = QAction("Lock position", self.owner)
        self.tray_lock.setCheckable(True)
        self.tray_lock.triggered.connect(self._on_lock)
        menu.addAction(show_all)
        menu.addAction(hide_all)
        menu.addAction(manage)
        menu.addAction(settings)
        menu.addAction(reload_action)
        menu.addSeparator()
        menu.addAction(self.tray_click_through)
        menu.addAction(self.tray_lock)
        menu.addAction(self.tray_autostart_action)
        menu.addSeparator()
        menu.addAction(exit_action)
        menu.aboutToShow.connect(self._sync_tray_checks)
        return menu

    def _sync_tray_checks(self) -> None:
        self._sync_autostart_action(self.tray_autostart_action)
        self.tray_click_through.blockSignals(True)
        self.tray_click_through.setChecked(bool(self.cfg["window"].get("click_through")))
        self.tray_click_through.setEnabled(self.tray_available)
        self.tray_click_through.blockSignals(False)
        self.tray_lock.blockSignals(True)
        self.tray_lock.setChecked(bool(self.cfg["window"].get("lock_position")))
        self.tray_lock.blockSignals(False)

    def _make_autostart_action(self, parent) -> QAction:
        action = QAction(AUTOSTART_ACTION_TEXT, parent)
        action.setCheckable(True)
        action.triggered.connect(self._on_autostart_triggered)
        self._sync_autostart_action(action)
        return action

    def _sync_autostart_action(self, action: QAction | None) -> None:
        if action is None:
            return
        action.setEnabled(self.autostart.supported)
        action.blockSignals(True)
        action.setChecked(self.autostart.is_enabled())
        action.blockSignals(False)
        action.setToolTip(self.autostart.tooltip())

    def _on_autostart_triggered(self, checked: bool = False) -> None:
        try:
            self.autostart.set_enabled(bool(checked))
        except OSError as exc:
            show_message(QMessageBox.Icon.Warning, APP_NAME, f"Could not update Start with Windows.\n{exc}")
        self._sync_autostart_action(self.tray_autostart_action)

    def populate_common_menu(self, menu: QMenu) -> None:
        manage = QAction("Add or remove clocks...", menu)
        manage.triggered.connect(self.select_cities)
        settings = QAction("Settings...", menu)
        settings.triggered.connect(self.open_settings)
        seconds = QAction("Show seconds", menu)
        seconds.setCheckable(True)
        seconds.setChecked(bool(self.cfg["display"].get("show_seconds")))
        seconds.triggered.connect(self.toggle_seconds)
        use_24h = QAction("24-hour clock", menu)
        use_24h.setCheckable(True)
        use_24h.setChecked(bool(self.cfg["display"].get("use_24h", True)))
        use_24h.triggered.connect(self.toggle_24h)
        reload_action = QAction("Reload config", menu)
        reload_action.triggered.connect(self.reload_config)
        menu.addAction(manage)
        menu.addAction(settings)
        menu.addSeparator()
        menu.addAction(seconds)
        menu.addAction(use_24h)
        menu.addAction(reload_action)
        menu.addAction(self._make_autostart_action(menu))

    def exit_action(self, parent: QWidget) -> QAction:
        action = QAction("Exit", parent)
        action.triggered.connect(self.exit_requested)
        return action

    def sync_windows(self) -> None:
        if self.quitting:
            return
        line_cities = self.line_cities()
        detached = self.detached_cities()
        detached_keys = {city_key(city) for city in detached}

        if line_cities:
            if self.line_window is None:
                self.line_window = LineClockWindow(self)
            else:
                self.line_window.rebuild_cards()
                self.line_window.apply_window_flags()
                self.line_window.apply_theme()
                min_width, min_height = self.line_window.minimum_line_size()
                self.line_window.set_capped_minimum(min_width, min_height)
                if self.line_window.width() < min_width or self.line_window.height() < min_height:
                    self.line_window.resize(
                        max(min_width, self.line_window.width()),
                        max(min_height, self.line_window.height()),
                    )
                self.line_window.show()
                self.line_window.refresh_times()
        elif self.line_window is not None:
            self.line_window.hide()
            self.line_window.deleteLater()
            self.line_window = None

        for key in list(self.detached_windows):
            if key not in detached_keys:
                self.detached_windows[key].hide()
                self.detached_windows[key].deleteLater()
                del self.detached_windows[key]

        for index, city in enumerate(detached):
            key = city_key(city)
            if key not in self.detached_windows:
                self.detached_windows[key] = SingleClockWindow(self, city, index)
            else:
                window = self.detached_windows[key]
                window.city = city
                window.window_cfg = city["window"]
                window.cascade_index = index
                window.apply_window_flags()
                window.apply_theme()
                min_width, min_height = window.minimum_clock_size()
                window.set_capped_minimum(min_width, min_height)
                if window.width() < min_width or window.height() < min_height:
                    window.resize(max(min_width, window.width()), max(min_height, window.height()))
                window.show()
                window.card.refresh_time()
        save_config(self.cfg)

    def refresh_all_windows(self) -> None:
        self.sync_windows()
        self.refresh_times()

    def toggle_seconds(self) -> None:
        self.cfg["display"]["show_seconds"] = not self.cfg["display"].get("show_seconds", False)
        self.refresh_all_windows()
        self.schedule_tick()

    def toggle_24h(self) -> None:
        self.cfg["display"]["use_24h"] = not self.cfg["display"].get("use_24h", True)
        self.refresh_all_windows()

    def set_click_through(self, enabled: bool) -> None:
        if enabled and not self.tray_available:
            get_logger().warning("click-through stays off because the system tray is unavailable")
            enabled = False
        self.cfg["window"]["click_through"] = enabled
        self.refresh_all_windows()

    def set_lock_position(self, enabled: bool) -> None:
        self.cfg["window"]["lock_position"] = enabled
        self.refresh_all_windows()

    def _on_click_through(self, checked: bool = False) -> None:
        self.set_click_through(bool(checked))

    def _on_lock(self, checked: bool = False) -> None:
        self.set_lock_position(bool(checked))

    def apply_settings(self, updated: dict) -> None:
        self.cfg = normalize_config(updated)
        if self.cfg["window"].get("click_through") and not self.tray_available:
            self.cfg["window"]["click_through"] = False
        self._apply_hotkey(report=True)
        self.refresh_all_windows()
        self.schedule_tick()

    def _apply_hotkey(self, report: bool) -> None:
        enabled = bool(self.cfg["hotkey"].get("enabled"))
        sequence = str(self.cfg["hotkey"].get("sequence", ""))
        message = self.hotkeys.apply(enabled, sequence)
        if message:
            get_logger().warning("%s", message)
            if report:
                show_message(QMessageBox.Icon.Warning, APP_NAME, message)

    def reload_config(self) -> None:
        try:
            loaded = load_user_config()
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
            show_message(QMessageBox.Icon.Critical, "Configuration error", str(exc))
            return
        if loaded.message:
            show_message(QMessageBox.Icon.Warning, "Configuration", loaded.message)
        self.cfg = loaded.config
        self._apply_hotkey(report=False)
        self.refresh_all_windows()
        self.schedule_tick()

    def apply_city_edits(self, edited: list[dict]) -> None:
        current = {city_key(city): city for city in self.cfg.get("cities", [])}
        merged: list[dict] = []
        for item in edited:
            existing = current.get(city_key(item))
            if existing is None:
                merged.append(item)
                continue
            existing["placement"] = item.get("placement", PLACEMENT_OFF)
            existing["enabled"] = existing["placement"] != PLACEMENT_OFF
            existing["custom_label"] = item.get("custom_label", "")
            existing["order"] = item.get("order", 0)
            merged.append(existing)
        self.cfg["cities"] = merged
        self.refresh_all_windows()
        self.show_all()

    def select_cities(self) -> None:
        dialog = CitySelectionDialog(self.cfg.get("cities", []), on_apply=self.apply_city_edits, parent=self.owner)
        dialog.exec()

    def open_settings(self) -> None:
        dialog = SettingsDialog(
            self.cfg,
            on_apply=self.apply_settings,
            on_check_updates=self.check_updates_now,
            tray_available=self.tray_available,
            parent=self.owner,
        )
        dialog.exec()

    def shift_line_city(self, key: str, steps: int) -> None:
        keys = [city_key(city) for city in self.line_cities()]
        apply_line_sequence(self.cfg["cities"], shifted_keys(keys, key, steps))
        self.refresh_all_windows()

    def remove_clock(self, key: str) -> None:
        for city in self.cfg.get("cities", []):
            if city_key(city) == key:
                city["placement"] = PLACEMENT_OFF
                city["enabled"] = False
                break
        self.refresh_all_windows()
        if not self.tray_available and not self.any_visible():
            self.exit_requested()

    def show_all(self) -> None:
        # The offscreen plugin warns on raise() and does not restack windows.
        # Always-on-top is the window flag, which does not need raise().
        restack = QGuiApplication.platformName() != "offscreen"
        if self.line_window is not None:
            self.line_window.show()
            if restack:
                self.line_window.raise_()
        for window in self.detached_windows.values():
            window.show()
            if restack:
                window.raise_()

    def hide_all(self) -> None:
        if self.line_window is not None:
            self.line_window.hide()
        for window in self.detached_windows.values():
            window.hide()

    def any_visible(self) -> bool:
        line_visible = self.line_window is not None and self.line_window.isVisible()
        return line_visible or any(window.isVisible() for window in self.detached_windows.values())

    def toggle_visibility(self) -> None:
        if self.any_visible():
            self.hide_all()
        else:
            self.show_all()

    def on_tray_activated(self, reason) -> None:
        if reason in {QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick}:
            self.toggle_visibility()

    def check_updates_now(self) -> None:
        self._schedule_version_result(manual=True)

    def maybe_check_updates(self) -> None:
        if self.cfg.get("updates", {}).get("check"):
            self._schedule_version_result(manual=False)

    def _schedule_version_result(self, manual: bool) -> None:
        def _deliver(tag: str | None) -> None:
            self._report_version(tag, manual)

        schedule_version_check(_deliver)
        self._version_bridges.append(_deliver)

    def _report_version(self, tag: str | None, manual: bool) -> None:
        if self.quitting:
            return
        if tag:
            show_message(
                QMessageBox.Icon.Information,
                APP_NAME,
                f"Version {tag} is available. This copy is {__version__}.\n\n"
                "Downloads are published on the project's GitHub releases page.",
            )
            return
        if manual:
            show_message(
                QMessageBox.Icon.Information,
                APP_NAME,
                f"No newer release was found. This copy is {__version__}. "
                "If you are offline, nothing was changed.",
            )

    def shutdown(self) -> None:
        if self._shut_down:
            return
        self._shut_down = True
        self.quitting = True
        self.timer.stop()
        self._screen_timer.stop()
        application = QGuiApplication.instance()
        if application is not None:
            for signal in (application.screenAdded, application.screenRemoved):
                try:
                    signal.disconnect(self._schedule_screen_fix)
                except (RuntimeError, TypeError):
                    pass
        try:
            self.hotkeys.clear()
        except Exception:
            get_logger().exception("could not release the hotkey")
        try:
            save_config_immediate(self.cfg)
        except Exception:
            get_logger().exception("could not save on exit")
        self.hide_all()
        if self.tray is not None:
            self.tray.hide()
        server = getattr(self.app, "_single_instance_server", None)
        if server is not None:
            server.close()

    def exit_requested(self) -> None:
        self.shutdown()
        self.app.quit()
