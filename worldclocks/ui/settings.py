"""Settings for theme, text, behavior, shortcuts, and configuration files."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from worldclocks.config import export_config, import_config
from worldclocks.hotkey import canonical_hotkey
from worldclocks.themes import parse_hex


class SettingsDialog(QDialog):
    def __init__(
        self,
        config: dict,
        on_apply: Callable[[dict], None],
        on_check_updates: Callable[[], None],
        tray_available: bool,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._source = config
        self._on_apply = on_apply
        self._on_check_updates = on_check_updates
        self._tray_available = tray_available
        self.setWindowTitle("Settings")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setMinimumSize(420, 480)
        self.resize(460, 640)
        self.setModal(True)

        display = config["display"]
        window = config["window"]
        hotkey = config["hotkey"]
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        form = QFormLayout()
        form.setSpacing(8)
        form.setContentsMargins(0, 0, 0, 0)
        root.addLayout(form)

        self.theme = QComboBox(self)
        self.theme.addItem("Dark", "dark")
        self.theme.addItem("Light", "light")
        self.theme.addItem("Custom", "custom")
        self.theme.setCurrentIndex(max(0, self.theme.findData(_theme_choice(display.get("theme", "black")))))
        form.addRow("Theme", self.theme)

        self.background = _color_button(str(display.get("custom_background", "#141414")))
        self.text_color = _color_button(str(display.get("custom_text", "#FFFFFF")))
        form.addRow("Custom background", self.background)
        form.addRow("Custom text", self.text_color)

        self.opacity = QSlider(Qt.Orientation.Horizontal, self)
        self.opacity.setRange(20, 100)
        self.opacity.setValue(round(float(window.get("opacity", 0.82)) * 100))
        self.opacity_label = QLabel(self)
        self.opacity.valueChanged.connect(lambda value: self.opacity_label.setText(f"{value}%"))
        self.opacity_label.setText(f"{self.opacity.value()}%")
        opacity_row = QHBoxLayout()
        opacity_row.addWidget(self.opacity, 1)
        opacity_row.addWidget(self.opacity_label)
        form.addRow("Opacity", opacity_row)

        self.font_family = QLineEdit(str(display.get("font_family", "Segoe UI")), self)
        form.addRow("Font", self.font_family)
        self.city_size = _spin(int(display.get("font_size_city", 11)), 6, 48)
        self.time_size = _spin(int(display.get("font_size_time", 20)), 8, 72)
        form.addRow("City size", self.city_size)
        form.addRow("Time size", self.time_size)

        self.use_24h = QCheckBox("24-hour clock", self)
        self.use_24h.setChecked(bool(display.get("use_24h", True)))
        self.seconds = QCheckBox("Show seconds", self)
        self.seconds.setChecked(bool(display.get("show_seconds", False)))
        self.show_date = QCheckBox("Show date", self)
        self.show_date.setChecked(bool(display.get("show_date", False)))
        self.show_offset = QCheckBox("Show UTC offset", self)
        self.show_offset.setChecked(bool(display.get("show_utc_offset", False)))
        self.show_difference = QCheckBox("Show difference from local time", self)
        self.show_difference.setChecked(bool(display.get("show_difference", False)))
        self.day_night = QCheckBox("Day and night indicator", self)
        self.day_night.setChecked(bool(display.get("show_day_night", False)))
        self.dst = QCheckBox("Notice when daylight saving is near", self)
        self.dst.setChecked(bool(display.get("show_dst_notice", True)))
        for box in (
            self.use_24h,
            self.seconds,
            self.show_date,
            self.show_offset,
            self.show_difference,
            self.day_night,
            self.dst,
        ):
            root.addWidget(box)

        self.always_on_top = QCheckBox("Always on top", self)
        self.always_on_top.setChecked(bool(window.get("always_on_top", True)))
        self.lock_position = QCheckBox("Lock position and size", self)
        self.lock_position.setChecked(bool(window.get("lock_position", False)))
        self.click_through = QCheckBox("Click-through (mouse clicks pass through the clocks)", self)
        self.click_through.setChecked(bool(window.get("click_through", False)) and tray_available)
        if not tray_available:
            self.click_through.setEnabled(False)
            self.click_through.setToolTip("Click-through needs a tray icon, otherwise the clocks cannot be turned off.")
        root.addWidget(self.always_on_top)
        root.addWidget(self.lock_position)
        root.addWidget(self.click_through)

        self.hotkey_enabled = QCheckBox("Global show/hide shortcut (Windows, opt-in)", self)
        self.hotkey_enabled.setChecked(bool(hotkey.get("enabled", False)))
        self.hotkey_sequence = QLineEdit(str(hotkey.get("sequence", "Ctrl+Alt+W")), self)
        self.hotkey_sequence.setPlaceholderText("Ctrl+Alt+W")
        root.addWidget(self.hotkey_enabled)
        form.addRow("Shortcut", self.hotkey_sequence)

        self.updates = QCheckBox("Check for a new version on startup", self)
        self.updates.setChecked(bool(config["updates"].get("check", False)))
        self.updates.setToolTip("Off by default. When on, the app requests the latest GitHub release after startup.")
        root.addWidget(self.updates)
        check_now = QPushButton("Check for updates now", self)
        check_now.clicked.connect(self._on_check_updates)
        root.addWidget(check_now)

        files = QHBoxLayout()
        export_button = QPushButton("Export configuration...", self)
        import_button = QPushButton("Import configuration...", self)
        export_button.clicked.connect(self._export)
        import_button.clicked.connect(self._import)
        files.addWidget(export_button)
        files.addWidget(import_button)
        root.addLayout(files)
        self.status = QLabel("", self)
        self.status.setWordWrap(True)
        root.addWidget(self.status)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def values(self) -> dict:
        config = {
            "window": dict(self._source["window"]),
            "display": dict(self._source["display"]),
            "hotkey": dict(self._source["hotkey"]),
            "updates": dict(self._source["updates"]),
            "cities": self._source["cities"],
        }
        choice = self.theme.currentData()
        config["display"]["theme"] = {"dark": "black", "light": "white", "custom": "custom"}.get(choice, "black")
        config["display"]["custom_background"] = self.background.color_hex
        config["display"]["custom_text"] = self.text_color.color_hex
        config["display"]["font_family"] = self.font_family.text().strip() or "Segoe UI"
        config["display"]["font_size_city"] = self.city_size.value()
        config["display"]["font_size_time"] = self.time_size.value()
        config["display"]["use_24h"] = self.use_24h.isChecked()
        config["display"]["show_seconds"] = self.seconds.isChecked()
        config["display"]["show_date"] = self.show_date.isChecked()
        config["display"]["show_utc_offset"] = self.show_offset.isChecked()
        config["display"]["show_difference"] = self.show_difference.isChecked()
        config["display"]["show_day_night"] = self.day_night.isChecked()
        config["display"]["show_dst_notice"] = self.dst.isChecked()
        config["window"]["opacity"] = self.opacity.value() / 100
        config["window"]["always_on_top"] = self.always_on_top.isChecked()
        config["window"]["lock_position"] = self.lock_position.isChecked()
        config["window"]["click_through"] = self.click_through.isChecked() and self._tray_available
        sequence = canonical_hotkey(self.hotkey_sequence.text())
        config["hotkey"]["sequence"] = sequence or "Ctrl+Alt+W"
        config["hotkey"]["enabled"] = self.hotkey_enabled.isChecked() and sequence is not None
        config["updates"]["check"] = self.updates.isChecked()
        return config

    def _accept(self) -> None:
        if self.hotkey_enabled.isChecked() and canonical_hotkey(self.hotkey_sequence.text()) is None:
            self.status.setText("The shortcut needs Ctrl or Alt and one letter or digit, such as Ctrl+Alt+W.")
            return
        self._on_apply(self.values())
        self.accept()

    def _export(self) -> None:
        path, _selected = QFileDialog.getSaveFileName(
            self,
            "Export configuration",
            "worldclocks-config.json",
            "JSON (*.json)",
        )
        if not path:
            return
        try:
            export_config(path, self.values())
        except OSError as exc:
            self.status.setText(f"Could not export: {exc}")
            return
        self.status.setText(f"Exported to {path}")

    def _import(self) -> None:
        path, _selected = QFileDialog.getOpenFileName(self, "Import configuration", "", "JSON (*.json)")
        if not path:
            return
        try:
            loaded = import_config(path)
        except (OSError, ValueError) as exc:
            self.status.setText(str(exc))
            return
        self._source = loaded
        self._on_apply(loaded)
        self.status.setText(f"Imported {path}")
        self.accept()


class _ColorButton(QPushButton):
    def __init__(self, color_hex: str):
        super().__init__(color_hex)
        self.color_hex = color_hex.upper()
        self.clicked.connect(self._pick)
        self._paint()

    def _paint(self) -> None:
        red, green, blue = parse_hex(self.color_hex, (20, 20, 20))
        self.setText(self.color_hex)
        self.setStyleSheet(f"background-color: rgb({red}, {green}, {blue}); color: white;")

    def _pick(self) -> None:
        color = QColorDialog.getColor(QColor(self.color_hex), self, "Choose color")
        if not color.isValid():
            return
        self.color_hex = color.name().upper()
        self._paint()


def _color_button(color_hex: str) -> _ColorButton:
    return _ColorButton(color_hex)


def _spin(value: int, low: int, high: int) -> QSpinBox:
    box = QSpinBox()
    box.setRange(low, high)
    box.setValue(value)
    return box


def _theme_choice(theme_name: str) -> str:
    if theme_name in {"white", "light"}:
        return "light"
    if theme_name == "custom":
        return "custom"
    return "dark"
