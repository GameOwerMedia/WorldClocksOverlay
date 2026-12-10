"""Tray icon artwork drawn at runtime, so the repository stays free of binary assets."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap


def clock_icon() -> QIcon:
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(QColor(255, 255, 255))
    painter.setBrush(QColor(20, 20, 20, 230))
    painter.drawEllipse(1, 1, 30, 30)
    painter.drawLine(16, 16, 16, 7)
    painter.drawLine(16, 16, 24, 19)
    painter.end()
    return QIcon(pixmap)
