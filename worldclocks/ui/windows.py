"""Frameless overlay windows for the shared strip and for one city."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QPoint, QRect, Qt
from PySide6.QtGui import QAction, QGuiApplication
from PySide6.QtWidgets import QFrame, QHBoxLayout, QMenu, QScrollArea, QSizeGrip, QVBoxLayout, QWidget

from worldclocks.cities import city_key, display_label
from worldclocks.config import (
    APP_NAME,
    DEFAULT_CITY_HEIGHT,
    DEFAULT_CITY_WIDTH,
    config_opacity,
    save_config,
)
from worldclocks.geometry import (
    ScreenRect,
    cascade_bottom_right,
    clamp_position,
    rect_is_visible,
    snap_bottom_right,
)
from worldclocks.themes import root_frame_stylesheet
from worldclocks.ui.cards import TimeCard, card_floor, measure_card_size

EDGE_PX = 6


def qt_screens() -> list[ScreenRect]:
    screens: list[ScreenRect] = []
    for screen in QGuiApplication.screens():
        geometry = screen.availableGeometry()
        if geometry.width() > 0 and geometry.height() > 0:
            screens.append(ScreenRect(geometry.x(), geometry.y(), geometry.width(), geometry.height()))
    if not screens:
        screens.append(ScreenRect(0, 0, 1280, 720))
    return screens


def _optional_coord(value: object) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def screen_rect_from_qrect(geometry: QRect) -> ScreenRect:
    return ScreenRect(geometry.x(), geometry.y(), max(1, geometry.width()), max(1, geometry.height()))


class OverlayWindow(QWidget):
    """Shared drag, scale, snap, and menu behavior.

    The window does not raise itself when it loses activation. Always-on-top
    is only the ``WindowStaysOnTopHint`` flag. A raise loop here used to cover
    the clock's own menus.
    """

    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.drag_active = False
        self.drag_offset = QPoint()
        self._resize_edge = ""
        self._resize_origin = QPoint()
        self._resize_geom = QRect()
        self._blocking_maximize = False
        self._applying_geometry = False
        self._geometry_ready = False

    def locked(self) -> bool:
        return bool(self.manager.cfg["window"].get("lock_position", False))

    def apply_window_flags(self) -> None:
        visible = self.isVisible()
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window | Qt.WindowType.WindowDoesNotAcceptFocus
        window_cfg = self.manager.cfg["window"]
        if window_cfg.get("always_on_top", True):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        if window_cfg.get("click_through", False) and self.manager.tray_available:
            flags |= Qt.WindowType.WindowTransparentForInput
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        if visible and not self.manager.quitting:
            self.show()

    def current_screen_geometry(self) -> QRect:
        center = self.frameGeometry().center()
        screen = QGuiApplication.screenAt(center)
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        if screen is None:
            return QRect(0, 0, 1280, 720)
        return screen.availableGeometry()

    def current_screen_rect(self) -> ScreenRect:
        return screen_rect_from_qrect(self.current_screen_geometry())

    def move(self, *args):  # noqa: N802
        """Clamp before the platform sees the point.

        Windows warns and refuses a move past its coordinate limit (about
        32767). Clamping here keeps that move on a reported screen.
        """
        if len(args) == 1:
            x, y = int(args[0].x()), int(args[0].y())
        else:
            x, y = int(args[0]), int(args[1])
        x, y = clamp_position(x, y, max(1, self.width()), max(1, self.height()), qt_screens())
        super().move(x, y)

    def setGeometry(self, *args):  # noqa: N802
        if len(args) == 1:
            rect = args[0]
            x, y, width, height = int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height())
        else:
            x, y, width, height = (int(args[0]), int(args[1]), int(args[2]), int(args[3]))
        x, y = clamp_position(x, y, max(1, width), max(1, height), qt_screens())
        super().setGeometry(x, y, width, height)

    def clamp_into_view(self, save_state: bool = False) -> None:
        screens = qt_screens()
        x, y = clamp_position(self.x(), self.y(), self.width(), self.height(), screens)
        if x != self.x() or y != self.y():
            self.move(x, y)
            if save_state and self._geometry_ready:
                self.save_window_state()

    def place_initially(
        self,
        width: int,
        height: int,
        saved_x,
        saved_y,
        snap: bool,
        move_to: Callable[[], None],
    ) -> None:
        self._applying_geometry = True
        try:
            self.resize(width, height)
            screens = qt_screens()
            x = _optional_coord(saved_x)
            y = _optional_coord(saved_y)
            visible = x is not None and y is not None and rect_is_visible(x, y, width, height, screens)
            if visible and not snap:
                self.move(x, y)
            if snap or not visible:
                move_to()
            self.clamp_into_view(save_state=False)
            self.show()
        finally:
            self._applying_geometry = False
            self._geometry_ready = True

    def _capped_minimum(self, width: int, height: int) -> tuple[int, int]:
        screen = self.current_screen_rect()
        return (
            max(40, min(width, max(40, screen.width - 8))),
            max(30, min(height, max(30, screen.height - 8))),
        )

    def set_capped_minimum(self, width: int, height: int) -> None:
        capped_width, capped_height = self._capped_minimum(width, height)
        self.setMinimumSize(capped_width, capped_height)

    def apply_size_limits(self) -> None:
        screen = self.current_screen_rect()
        self.setMaximumSize(max(self.minimumWidth(), screen.width), max(self.minimumHeight(), screen.height))

    def showMaximized(self) -> None:  # noqa: N802
        """A frameless overlay must not fill the screen."""
        return

    def changeEvent(self, event) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() != QEvent.Type.WindowStateChange or self._blocking_maximize:
            return
        maximized = bool(self.windowState() & Qt.WindowState.WindowMaximized)
        if maximized:
            self._blocking_maximize = True
            try:
                self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMaximized)
            finally:
                self._blocking_maximize = False
            return
        if self.manager.cfg["window"].get("always_on_top", True) and not self.isMinimized():
            if not (self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint):
                self.apply_window_flags()

    def _hit_edge(self, local: QPoint) -> str:
        if self.locked():
            return ""
        margin = EDGE_PX
        left = local.x() <= margin
        right = local.x() >= self.width() - margin
        top = local.y() <= margin
        bottom = local.y() >= self.height() - margin
        edge = ""
        if top:
            edge += "t"
        if bottom:
            edge += "b"
        if left:
            edge += "l"
        if right:
            edge += "r"
        return edge

    def _resize_to(self, global_pos: QPoint) -> None:
        delta_x = global_pos.x() - self._resize_origin.x()
        delta_y = global_pos.y() - self._resize_origin.y()
        geom = self._resize_geom
        x, y = geom.x(), geom.y()
        width, height = geom.width(), geom.height()
        min_w = max(1, self.minimumWidth())
        min_h = max(1, self.minimumHeight())
        max_w = max(min_w, self.maximumWidth())
        max_h = max(min_h, self.maximumHeight())
        if "r" in self._resize_edge:
            width = max(min_w, min(max_w, width + delta_x))
        if "b" in self._resize_edge:
            height = max(min_h, min(max_h, height + delta_y))
        if "l" in self._resize_edge:
            width = max(min_w, min(max_w, width - delta_x))
            x = geom.x() + geom.width() - width
        if "t" in self._resize_edge:
            height = max(min_h, min(max_h, height - delta_y))
            y = geom.y() + geom.height() - height
        self.setGeometry(x, y, width, height)

    def move_grip(self, grip: QSizeGrip, root: QWidget) -> None:
        if self.locked():
            grip.hide()
            return
        grip.show()
        grip.move(max(0, root.width() - grip.width() - 5), max(0, root.height() - grip.height() - 5))
        grip.raise_()

    def begin_drag(self, event) -> None:
        if self.locked() or event.button() != Qt.MouseButton.LeftButton:
            event.ignore()
            return
        self.drag_active = True
        self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        event.accept()

    def continue_drag(self, event) -> None:
        if self.locked() or not self.drag_active or not (event.buttons() & Qt.MouseButton.LeftButton):
            return
        self.clear_snap()
        self.move(event.globalPosition().toPoint() - self.drag_offset)
        event.accept()

    def end_drag(self, event) -> None:
        self.drag_active = False
        self.clamp_into_view(save_state=False)
        self.save_window_state()
        event.accept()

    def clear_snap(self) -> None:
        raise NotImplementedError

    def save_window_state(self) -> None:
        raise NotImplementedError

    def scale_by(self, delta_steps: float) -> None:
        raise NotImplementedError

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and not self.locked():
            edge = self._hit_edge(event.position().toPoint())
            if edge:
                self._resize_edge = edge
                self._resize_origin = event.globalPosition().toPoint()
                self._resize_geom = self.geometry()
                event.accept()
                return
        self.begin_drag(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._resize_edge:
            self._resize_to(event.globalPosition().toPoint())
            event.accept()
            return
        self.continue_drag(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._resize_edge:
            self._resize_edge = ""
            self.clamp_into_view(save_state=False)
            self.save_window_state()
            event.accept()
            return
        self.end_drag(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        if self.locked():
            event.ignore()
            return
        self.scale_by(0.05 if event.angleDelta().y() > 0 else -0.05)
        event.accept()


class SingleClockWindow(OverlayWindow):
    def __init__(self, manager, city: dict, cascade_index: int):
        super().__init__(manager)
        self.city = city
        self.cascade_index = cascade_index
        self.window_cfg = city["window"]
        self.apply_window_flags()
        self.setWindowTitle(f"{APP_NAME} - {display_label(city)}")

        self.outer_layout = QVBoxLayout(self)
        self.outer_layout.setContentsMargins(0, 0, 0, 0)
        self.root = QFrame(self)
        self.root.setObjectName("rootFrame")
        self.outer_layout.addWidget(self.root)
        self.root_layout = QVBoxLayout(self.root)
        self.root_layout.setContentsMargins(8, 8, 8, 8)
        self.card = TimeCard(
            city,
            manager.cfg["display"],
            float(self.window_cfg.get("scale", 1.0)),
            config_opacity(manager.cfg),
        )
        self.root_layout.addWidget(self.card)
        self.size_grip = QSizeGrip(self.root)
        self.size_grip.setFixedSize(10, 10)
        self.apply_theme()
        self.apply_size_limits()
        self.apply_initial_geometry()
        self.card.refresh_time()

    def clear_snap(self) -> None:
        self.window_cfg["snap_bottom_right"] = False

    def apply_theme(self) -> None:
        opacity = config_opacity(self.manager.cfg)
        self.root.setStyleSheet(root_frame_stylesheet(self.manager.cfg["display"], opacity))
        self.card.city = self.city
        self.card.display_cfg = self.manager.cfg["display"]
        self.card.opacity = opacity
        self.card.scale = float(self.window_cfg.get("scale", 1.0))
        self.card.apply_theme()
        self.card.refresh_time()
        self.card.update_fonts()
        self.move_grip(self.size_grip, self.root)

    def minimum_clock_size(self) -> tuple[int, int]:
        width, height = card_floor(float(self.window_cfg.get("scale", 1.0)))
        return width + 12, height + 12

    def apply_initial_geometry(self) -> None:
        min_width, min_height = self.minimum_clock_size()
        self.set_capped_minimum(min_width, min_height)
        width = max(min_width, int(self.window_cfg.get("width", DEFAULT_CITY_WIDTH)))
        height = max(min_height, int(self.window_cfg.get("height", DEFAULT_CITY_HEIGHT)))
        self.place_initially(
            width,
            height,
            self.window_cfg.get("x"),
            self.window_cfg.get("y"),
            bool(self.window_cfg.get("snap_bottom_right", True)),
            lambda: self.snap_bottom_right(save_state=False),
        )

    def snap_bottom_right(self, save_state: bool = True) -> None:
        screen = self.current_screen_rect()
        x, y = cascade_bottom_right(self.width(), self.height(), screen, self.cascade_index)
        self.move(x, y)
        self.window_cfg["snap_bottom_right"] = True
        if save_state:
            self.save_window_state()

    def save_window_state(self) -> None:
        self.window_cfg["x"] = int(self.x())
        self.window_cfg["y"] = int(self.y())
        self.window_cfg["width"] = int(self.width())
        self.window_cfg["height"] = int(self.height())
        save_config(self.manager.cfg)

    def scale_by(self, delta_steps: float) -> None:
        from worldclocks.config import next_scale, scaled_dimension

        current = float(self.window_cfg.get("scale", 1.0))
        updated = next_scale(current, delta_steps)
        if updated == current:
            return
        old_width = self.width()
        old_height = self.height()
        self.window_cfg["scale"] = updated
        self.card.scale = updated
        min_width, min_height = self.minimum_clock_size()
        self.set_capped_minimum(min_width, min_height)
        self.resize(
            scaled_dimension(old_width, current, updated, min_width),
            scaled_dimension(old_height, current, updated, min_height),
        )
        self.card.update_fonts()
        self.clamp_into_view(save_state=False)
        self.save_window_state()

    def close_clock(self) -> None:
        self.manager.remove_clock(city_key(self.city))

    def closeEvent(self, event) -> None:  # noqa: N802
        if self.manager.quitting:
            event.accept()
            return
        event.ignore()
        self.close_clock()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        min_width, min_height = self.minimum_clock_size()
        self.set_capped_minimum(min_width, min_height)
        self.move_grip(self.size_grip, self.root)
        self.card.update_fonts()
        if self._applying_geometry or not self._geometry_ready:
            return
        self.save_window_state()

    def contextMenuEvent(self, event) -> None:  # noqa: N802
        menu = QMenu(self)
        self.manager.populate_common_menu(menu)
        menu.addSeparator()
        snap = QAction("Snap to bottom-right", self)
        snap.triggered.connect(self.snap_bottom_right)
        save = QAction("Save position", self)
        save.triggered.connect(self.save_window_state)
        close = QAction("Close this clock", self)
        close.triggered.connect(self.close_clock)
        menu.addAction(snap)
        menu.addAction(save)
        menu.addSeparator()
        menu.addAction(close)
        menu.addAction(self.manager.exit_action(self))
        menu.exec(event.globalPos())


class LineClockWindow(OverlayWindow):
    def __init__(self, manager):
        super().__init__(manager)
        self.cards: list[TimeCard] = []
        self.apply_window_flags()
        self.setWindowTitle(f"{APP_NAME} - Line Window")
        self.outer_layout = QVBoxLayout(self)
        self.outer_layout.setContentsMargins(0, 0, 0, 0)
        self.root = QFrame(self)
        self.root.setObjectName("rootFrame")
        self.outer_layout.addWidget(self.root)
        self.root_layout = QVBoxLayout(self.root)
        self.root_layout.setContentsMargins(8, 8, 8, 8)
        self.root_layout.setSpacing(0)
        self.cards_host = QWidget()
        self.cards_layout = QHBoxLayout(self.cards_host)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setSpacing(8)
        self.scroll = QScrollArea(self.root)
        self.scroll.setObjectName("clockScroll")
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidgetResizable(False)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.scroll.setWidget(self.cards_host)
        self.root_layout.addWidget(self.scroll)
        self.size_grip = QSizeGrip(self.root)
        self.size_grip.setFixedSize(10, 10)
        self.rebuild_cards()
        self.apply_theme()
        self.apply_size_limits()
        self.apply_initial_geometry()
        self.refresh_times()

    def clear_snap(self) -> None:
        self.manager.cfg["window"]["snap_bottom_right"] = False

    def line_cities(self) -> list[dict]:
        return self.manager.line_cities()

    def apply_theme(self) -> None:
        opacity = config_opacity(self.manager.cfg)
        self.root.setStyleSheet(root_frame_stylesheet(self.manager.cfg["display"], opacity))
        for card in self.cards:
            card.display_cfg = self.manager.cfg["display"]
            card.opacity = opacity
            card.apply_theme()
            card.update_fonts()
        self.move_grip(self.size_grip, self.root)

    def rebuild_cards(self) -> None:
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.cards = []
        scale = float(self.manager.cfg["window"].get("scale", 1.0))
        opacity = config_opacity(self.manager.cfg)
        show_handles = len(self.line_cities()) > 1 and not self.locked()
        for city in self.line_cities():
            card = TimeCard(city, self.manager.cfg["display"], scale, opacity)
            card.reorder_callback = self._reorder_card
            card.set_reorder_enabled(show_handles)
            self.cards_layout.addWidget(card)
            self.cards.append(card)
        self._fit_card_strip()

    def _fit_card_strip(self) -> None:
        hint = self.cards_layout.sizeHint()
        viewport = self.scroll.viewport()
        width = max(hint.width(), viewport.width())
        height = max(hint.height(), viewport.height(), 1)
        self.cards_host.setMinimumSize(max(1, hint.width()), max(1, hint.height()))
        self.cards_host.resize(max(1, width), height)

    def _reorder_card(self, city: dict, steps: int) -> None:
        self.manager.shift_line_city(city_key(city), steps)

    def minimum_line_size(self) -> tuple[int, int]:
        cities = self.line_cities()
        if not cities:
            return 120, 50
        scale = float(self.manager.cfg["window"].get("scale", 1.0))
        card_width, card_height = card_floor(scale)
        # Extra clocks scroll instead of overlapping. The window itself stays one card wide.
        return card_width + 16, card_height + 12

    def preferred_line_size(self) -> tuple[int, int]:
        cities = self.line_cities()
        if not cities:
            return self.minimum_line_size()
        scale = float(self.manager.cfg["window"].get("scale", 1.0))
        sizes = [measure_card_size(display_label(city), self.manager.cfg["display"], scale) for city in cities]
        width = sum(item[0] for item in sizes) + max(0, (len(sizes) - 1) * self.cards_layout.spacing()) + 16
        height = max(item[1] for item in sizes) + 12
        floor_w, floor_h = self.minimum_line_size()
        return max(width, floor_w), max(height, floor_h)

    def apply_initial_geometry(self) -> None:
        min_width, min_height = self.minimum_line_size()
        self.set_capped_minimum(min_width, min_height)
        saved_width = int(self.manager.cfg["window"].get("width", min_width))
        saved_height = int(self.manager.cfg["window"].get("height", min_height))
        self.place_initially(
            max(min_width, saved_width),
            max(min_height, saved_height),
            self.manager.cfg["window"].get("x"),
            self.manager.cfg["window"].get("y"),
            bool(self.manager.cfg["window"].get("snap_bottom_right", True)),
            lambda: self.snap_bottom_right(save_state=False),
        )
        self._fit_card_strip()
        for card in self.cards:
            card.update_fonts()

    def snap_bottom_right(self, save_state: bool = True) -> None:
        screen = self.current_screen_rect()
        x, y = snap_bottom_right(self.width(), self.height(), screen)
        self.move(x, y)
        self.manager.cfg["window"]["snap_bottom_right"] = True
        if save_state:
            self.save_window_state()

    def save_window_state(self) -> None:
        self.manager.cfg["window"]["x"] = int(self.x())
        self.manager.cfg["window"]["y"] = int(self.y())
        self.manager.cfg["window"]["width"] = int(self.width())
        self.manager.cfg["window"]["height"] = int(self.height())
        save_config(self.manager.cfg)

    def refresh_times(self) -> None:
        for card in self.cards:
            card.refresh_time()

    def scale_by(self, delta_steps: float) -> None:
        from worldclocks.config import next_scale, scaled_dimension

        current = float(self.manager.cfg["window"].get("scale", 1.0))
        updated = next_scale(current, delta_steps)
        if updated == current:
            return
        old_width = self.width()
        old_height = self.height()
        self.manager.cfg["window"]["scale"] = updated
        for card in self.cards:
            card.scale = updated
        min_width, min_height = self.minimum_line_size()
        self.set_capped_minimum(min_width, min_height)
        self.resize(
            scaled_dimension(old_width, current, updated, min_width),
            scaled_dimension(old_height, current, updated, min_height),
        )
        for card in self.cards:
            card.update_fonts()
        self.clamp_into_view(save_state=False)
        self.save_window_state()

    def closeEvent(self, event) -> None:  # noqa: N802
        if self.manager.quitting:
            event.accept()
            return
        if not self.manager.tray_available:
            event.accept()
            self.manager.exit_requested()
            return
        event.ignore()
        self.hide()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        min_width, min_height = self.minimum_line_size()
        self.set_capped_minimum(min_width, min_height)
        self.move_grip(self.size_grip, self.root)
        self._fit_card_strip()
        for card in self.cards:
            card.update_fonts()
        if self._applying_geometry or not self._geometry_ready:
            return
        self.save_window_state()

    def contextMenuEvent(self, event) -> None:  # noqa: N802
        menu = QMenu(self)
        self.manager.populate_common_menu(menu)
        menu.addSeparator()
        snap = QAction("Snap to bottom-right", self)
        snap.triggered.connect(self.snap_bottom_right)
        save = QAction("Save position", self)
        save.triggered.connect(self.save_window_state)
        hide = QAction("Hide line window", self)
        hide.triggered.connect(self.hide)
        menu.addAction(snap)
        menu.addAction(save)
        menu.addSeparator()
        menu.addAction(hide)
        menu.addAction(self.manager.exit_action(self))
        menu.exec(event.globalPos())
