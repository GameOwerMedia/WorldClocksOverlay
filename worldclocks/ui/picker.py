"""City picker."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from worldclocks.cities import city_matches_query, ordered_cities
from worldclocks.config import PLACEMENT_LINE, PLACEMENT_OFF, PLACEMENT_WINDOW


class CitySelectionDialog(QDialog):
    def __init__(
        self,
        cities: list[dict],
        on_apply: Callable[[list[dict]], None] | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.on_apply = on_apply
        self.rows: list[_CityRow] = []
        self._drag_row: _CityRow | None = None
        self.setWindowTitle("Manage clocks")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setMinimumSize(640, 360)
        self.resize(680, 680)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        header = QLabel(
            "Choose Off, Line window, or Separate window. "
            "Search ignores accents, so sao finds São Paulo and warszawa finds Warsaw. "
            "Drag the handle, or use the arrows, to reorder."
        )
        header.setWordWrap(True)
        layout.addWidget(header)
        self.summary_label = QLabel()
        layout.addWidget(self.summary_label)
        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("Search by city, alias, or timezone...")
        self.search_input.textChanged.connect(self.filter_items)
        layout.addWidget(self.search_input)

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(self.scroll_area)
        self.scroll_content = QWidget(self.scroll_area)
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(8, 8, 8, 8)
        self.scroll_layout.setSpacing(8)
        self.scroll_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        for city in ordered_cities(cities):
            row = _CityRow(city, self.scroll_content, self)
            self.scroll_layout.addWidget(row)
            self.rows.append(row)
        self.scroll_area.setWidget(self.scroll_content)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        apply_button = buttons.addButton("Apply", QDialogButtonBox.ButtonRole.AcceptRole)
        apply_button.clicked.connect(self.apply_selection)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.update_summary()

    def filter_items(self, text: str) -> None:
        for row in self.rows:
            row.setVisible(city_matches_query(row.query_city(), text))

    def update_summary(self) -> None:
        placements = [row.placement() for row in self.rows]
        line_count = sum(1 for value in placements if value == PLACEMENT_LINE)
        separate_count = sum(1 for value in placements if value == PLACEMENT_WINDOW)
        self.summary_label.setText(
            f"Active clocks: {line_count + separate_count} | "
            f"Line window: {line_count} | Separate windows: {separate_count}"
        )

    def edited_cities(self) -> list[dict]:
        edited: list[dict] = []
        for index, row in enumerate(self.rows):
            city = dict(row.city)
            city["window"] = dict(row.city.get("window", {}))
            city["placement"] = row.placement()
            city["enabled"] = city["placement"] != PLACEMENT_OFF
            city["custom_label"] = row.custom_text()
            city["order"] = index
            edited.append(city)
        return edited

    def apply_selection(self) -> None:
        if self.on_apply is not None:
            self.on_apply(self.edited_cities())
        self.update_summary()
        self.accept()

    def move_row(self, row: _CityRow, direction: int) -> None:
        index = self.rows.index(row)
        target = index + direction
        if target < 0 or target >= len(self.rows):
            return
        self._move_index(index, target)

    def begin_row_drag(self, row: _CityRow) -> None:
        self._drag_row = row

    def finish_row_drag(self, global_y: float) -> None:
        source = self._drag_row
        self._drag_row = None
        if source is None or source not in self.rows:
            return
        target_index = 0
        for index, row in enumerate(self.rows):
            if not row.isVisible():
                continue
            center = row.mapToGlobal(row.rect().center()).y()
            if global_y > center:
                target_index = index
        self._move_index(self.rows.index(source), target_index)

    def _move_index(self, index: int, target: int) -> None:
        if index == target:
            return
        row = self.rows.pop(index)
        self.rows.insert(target, row)
        while self.scroll_layout.count():
            self.scroll_layout.takeAt(0)
        for item in self.rows:
            self.scroll_layout.addWidget(item)
        self.update_summary()


class _RowHandle(QLabel):
    def __init__(self, row: _CityRow):
        super().__init__("⋮⋮", row)
        self.row = row
        self._pressed = False
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Drag to reorder")

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.row.dialog.begin_row_drag(self.row)
            event.accept()
            return
        event.ignore()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._pressed:
            self._pressed = False
            self.row.dialog.finish_row_drag(event.globalPosition().y())
            event.accept()
            return
        event.ignore()


class _CityRow(QWidget):
    def __init__(self, city: dict, parent: QWidget, dialog: CitySelectionDialog):
        super().__init__(parent)
        self.city = city
        self.dialog = dialog
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(8)
        layout.addWidget(_RowHandle(self))
        label = QLabel(f"{city['label']} ({city['timezone']})", self)
        label.setWordWrap(True)
        label.setMinimumWidth(0)
        label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout.addWidget(label, 1)
        self.custom = QLineEdit(self)
        self.custom.setPlaceholderText("Custom label")
        self.custom.setText(str(city.get("custom_label") or ""))
        self.custom.setMaximumWidth(140)
        layout.addWidget(self.custom)
        self.combo = QComboBox(self)
        self.combo.addItem("Off", PLACEMENT_OFF)
        self.combo.addItem("Line window", PLACEMENT_LINE)
        self.combo.addItem("Separate window", PLACEMENT_WINDOW)
        self.combo.setCurrentIndex(max(0, self.combo.findData(city.get("placement", PLACEMENT_OFF))))
        self.combo.currentIndexChanged.connect(dialog.update_summary)
        layout.addWidget(self.combo)
        up = QPushButton("Up", self)
        down = QPushButton("Down", self)
        up.clicked.connect(lambda: dialog.move_row(self, -1))
        down.clicked.connect(lambda: dialog.move_row(self, 1))
        layout.addWidget(up)
        layout.addWidget(down)

    def placement(self) -> str:
        value = self.combo.currentData()
        return value if isinstance(value, str) else PLACEMENT_OFF

    def custom_text(self) -> str:
        return self.custom.text().strip()[:40]

    def query_city(self) -> dict:
        city = dict(self.city)
        city["custom_label"] = self.custom_text()
        return city
