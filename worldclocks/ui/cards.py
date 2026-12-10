"""One clock card."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont, QFontDatabase, QFontMetrics
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout

from worldclocks.cities import display_label
from worldclocks.config import MIN_CITY_FONT_SIZE, MIN_TIME_FONT_SIZE
from worldclocks.themes import card_stylesheet
from worldclocks.timefmt import (
    dst_notice,
    format_clock_date,
    format_clock_time,
    format_utc_offset,
    format_zone_difference,
    is_daytime,
    sample_time_text,
)

_family_cache: dict[str, str] = {}


def resolved_family(requested: str) -> str:
    """Use the requested family only when the machine actually has it.

    Asking Qt for a missing family (Segoe UI on macOS and Linux) makes it log
    a warning while it builds aliases.
    """
    cached = _family_cache.get(requested)
    if cached is not None:
        return cached
    installed = set(QFontDatabase.families())
    chosen = ""
    for name in (requested, "Segoe UI", "DejaVu Sans", "Helvetica Neue", "Helvetica", "Arial", "Noto Sans", "Ubuntu"):
        if name and name in installed:
            chosen = name
            break
    # An empty result means "use Qt's default". Naming a generic family such as
    # "Sans Serif" makes macOS log a missing-font warning.
    _family_cache[requested] = chosen
    return chosen


def make_font(family: str, size: int) -> QFont:
    chosen = resolved_family(family)
    if not chosen:
        font = QFont()
        font.setPointSize(size)
        return font
    return QFont(chosen, size)


class _ReorderHandle(QLabel):
    def __init__(self, card: TimeCard):
        super().__init__("⋮⋮")
        self.card = card
        self.setToolTip("Drag sideways to reorder")
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self.card.handle_pressed(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self.card.handle_released(event)


class TimeCard(QFrame):
    def __init__(self, city: dict, display_cfg: dict, scale: float, opacity: float):
        super().__init__()
        self.city = city
        self.display_cfg = display_cfg
        self.scale = scale
        self.opacity = opacity
        self.current_time_text = "--:--"
        self.dst_text = ""

        self.reorder_callback = None
        self._drag_origin_x: float | None = None
        self.setObjectName("timeCard")
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(8, 5, 8, 5)
        self.layout_box.setSpacing(0)
        self.layout_box.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.handle = _ReorderHandle(self)
        self.handle.hide()

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.addWidget(self.handle)
        self._full_city = self._city_text()
        self._full_time = self.current_time_text
        self._full_meta = ""
        self.city_label_widget = QLabel(self._full_city)
        self.city_label_widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
        _allow_shrink(self.city_label_widget)
        header.addWidget(self.city_label_widget, 1)

        self.time_label_widget = QLabel(self.current_time_text)
        self.time_label_widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
        _allow_shrink(self.time_label_widget)
        self.meta_label_widget = QLabel("")
        self.meta_label_widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
        _allow_shrink(self.meta_label_widget)
        self.meta_label_widget.hide()

        self.layout_box.addLayout(header)
        self.layout_box.addWidget(self.time_label_widget)
        self.layout_box.addWidget(self.meta_label_widget)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        floor_width, floor_height = card_floor(scale)
        self.setMinimumSize(floor_width, floor_height)
        self.apply_theme()
        self.update_fonts()

    def apply_theme(self) -> None:
        self.setStyleSheet(card_stylesheet(self.display_cfg, self.opacity))

    def font_family(self) -> str:
        family = self.display_cfg.get("font_family", "Segoe UI")
        return family if isinstance(family, str) and family.strip() else "Segoe UI"

    def _city_text(self) -> str:
        return display_label(self.city).upper()

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        width, height = card_floor(self.scale)
        return QSize(width, height)

    def _available_text_width(self) -> int:
        margins = self.layout_box.contentsMargins()
        available = self.width() - margins.left() - margins.right()
        if self.handle.isVisible():
            available -= self.handle.sizeHint().width() + 4
        return available

    def _elide(self, label: QLabel, text: str) -> None:
        label.setToolTip(text)
        available = self._available_text_width()
        # Before the card is laid out its width is the floor, or still zero. Keep the full
        # string until there is a real width, then elide only when the text does not fit.
        if available < 12:
            label.setText(text)
            return
        metrics = QFontMetrics(label.font())
        if metrics.horizontalAdvance(text) <= available:
            label.setText(text)
            return
        label.setText(metrics.elidedText(text, Qt.TextElideMode.ElideRight, available))

    def _fit_font_size(self, text: str, target_height: int, target_width: int, base_size: int, min_size: int) -> int:
        size = max(min_size, base_size)
        while size > min_size:
            font = make_font(self.font_family(), size)
            font.setBold(True)
            metrics = QFontMetrics(font)
            if metrics.horizontalAdvance(text) <= target_width and metrics.height() <= target_height:
                return size
            size -= 1
        return min_size

    def update_fonts(self) -> None:
        horizontal_margin = max(3, min(8, self.width() // 16))
        vertical_margin = max(2, min(6, self.height() // 16))
        self.layout_box.setContentsMargins(horizontal_margin, vertical_margin, horizontal_margin, vertical_margin)

        content_width = max(36, self.width() - (horizontal_margin * 2))
        content_height = max(24, self.height() - (vertical_margin * 2))
        meta_share = 0.18 if self.meta_label_widget.isVisible() else 0
        city_height = max(8, int(content_height * 0.32))
        time_height = max(12, int(content_height * (0.56 - meta_share)))

        base_city = max(MIN_CITY_FONT_SIZE, int(self.display_cfg.get("font_size_city", 11) * self.scale))
        base_time = max(MIN_TIME_FONT_SIZE, int(self.display_cfg.get("font_size_time", 17) * self.scale))
        city_text = self._full_city or "CITY"
        city_size = self._fit_font_size(city_text, city_height, content_width, base_city, MIN_CITY_FONT_SIZE)
        time_size = self._fit_font_size(
            sample_time_text(self.display_cfg),
            time_height,
            content_width,
            base_time,
            MIN_TIME_FONT_SIZE,
        )

        city_font = make_font(self.font_family(), city_size)
        city_font.setBold(True)
        self.city_label_widget.setFont(city_font)
        time_font = make_font(self.font_family(), time_size)
        time_font.setBold(True)
        self.time_label_widget.setFont(time_font)
        meta_font = make_font(self.font_family(), max(MIN_CITY_FONT_SIZE, city_size - 1))
        self.meta_label_widget.setFont(meta_font)
        self._elide(self.city_label_widget, self._full_city)
        self._elide(self.time_label_widget, self._full_time)
        if self._full_meta:
            self._elide(self.meta_label_widget, self._full_meta)

    def refresh_time(self) -> None:
        timezone_name = str(self.city.get("timezone", "UTC"))
        try:
            zone = ZoneInfo(timezone_name)
            now = datetime.now(zone)
            self.current_time_text = format_clock_time(now, self.display_cfg)
            self._full_time = self.current_time_text
            self._apply_city_marker(now)
            self._apply_meta(now, timezone_name)
            self.setToolTip(self._tooltip(now, timezone_name))
        except ZoneInfoNotFoundError:
            self._show_time_error("TZ ERR")
        except (TypeError, ValueError, OSError, OverflowError):
            self._show_time_error("ERR")

    def _show_time_error(self, text: str) -> None:
        self.current_time_text = text
        self._full_time = text
        self._full_meta = ""
        self.time_label_widget.setText(text)
        self.meta_label_widget.clear()
        self.meta_label_widget.hide()

    def _apply_city_marker(self, now: datetime) -> None:
        label = display_label(self.city).upper()
        if self.display_cfg.get("show_day_night"):
            label = f"{label}  {'☀' if is_daytime(now) else '☾'}"
        self._full_city = label
        self._elide(self.city_label_widget, label)
        self._elide(self.time_label_widget, self._full_time)

    def _apply_meta(self, now: datetime, timezone_name: str) -> None:
        parts: list[str] = []
        if self.display_cfg.get("show_date"):
            parts.append(format_clock_date(now))
        if self.display_cfg.get("show_utc_offset"):
            parts.append(format_utc_offset(now))
        if self.display_cfg.get("show_difference"):
            parts.append(format_zone_difference(now, datetime.now().astimezone()))
        notice = ""
        if self.display_cfg.get("show_dst_notice", True):
            notice = dst_notice(timezone_name, now) or ""
            if notice:
                parts.append(notice)
        self.dst_text = notice
        if parts:
            self._full_meta = "  ".join(parts)
            self.meta_label_widget.show()
            self._elide(self.meta_label_widget, self._full_meta)
        else:
            self._full_meta = ""
            self.meta_label_widget.clear()
            self.meta_label_widget.hide()

    def _tooltip(self, now: datetime, timezone_name: str) -> str:
        lines = [
            display_label(self.city),
            timezone_name,
            format_utc_offset(now),
            f"{format_zone_difference(now, datetime.now().astimezone())} vs local",
        ]
        notice = dst_notice(timezone_name, now, within_days=366)
        if notice:
            lines.append(f"Upcoming offset change: {notice}")
        if self.display_cfg.get("show_day_night"):
            lines.append("Day" if is_daytime(now) else "Night")
        return "\n".join(lines)

    def set_reorder_enabled(self, enabled: bool) -> None:
        self.handle.setVisible(enabled and self.reorder_callback is not None)

    def handle_pressed(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_origin_x = event.globalPosition().x()
            event.accept()
            return
        event.ignore()

    def handle_released(self, event) -> None:
        if self._drag_origin_x is None or self.reorder_callback is None:
            event.ignore()
            return
        delta = event.globalPosition().x() - self._drag_origin_x
        self._drag_origin_x = None
        width = max(1, self.width())
        steps = int(round(delta / width))
        if steps != 0:
            self.reorder_callback(self.city, steps)
        event.accept()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt API
        super().resizeEvent(event)
        self.update_fonts()


def card_floor(scale: float) -> tuple[int, int]:
    """Smallest card that still shows an elided name and a time."""
    factor = max(0.6, float(scale))
    return max(64, round(72 * factor)), max(36, round(44 * factor))


def _allow_shrink(label: QLabel) -> None:
    label.setMinimumWidth(0)
    label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)


def measure_card_size(label: str, display_cfg: dict, scale: float) -> tuple[int, int]:
    family = display_cfg.get("font_family", "Segoe UI")
    if not isinstance(family, str) or not family.strip():
        family = "Segoe UI"
    city_font = make_font(family, MIN_CITY_FONT_SIZE)
    city_font.setBold(True)
    time_font = make_font(family, MIN_TIME_FONT_SIZE)
    time_font.setBold(True)
    city_metrics = QFontMetrics(city_font)
    time_metrics = QFontMetrics(time_font)
    shown = label.upper()
    if display_cfg.get("show_day_night"):
        shown = f"{shown}  ☀"
    city_width = city_metrics.horizontalAdvance(shown)
    time_width = time_metrics.horizontalAdvance(sample_time_text(display_cfg))
    meta = _sample_meta(display_cfg)
    meta_width = city_metrics.horizontalAdvance(meta) if meta else 0
    width = max(city_width, time_width, meta_width) + 16
    height = city_metrics.height() + time_metrics.height() + (city_metrics.height() if meta else 0) + 10
    factor = max(1.0, float(scale))
    return round(width * factor), round(height * factor)


def _sample_meta(display_cfg: dict) -> str:
    parts: list[str] = []
    if display_cfg.get("show_date"):
        parts.append("31 Dec")
    if display_cfg.get("show_utc_offset"):
        parts.append("UTC+12:45")
    if display_cfg.get("show_difference"):
        parts.append("+13:45")
    return "  ".join(parts)
