"""Render README screenshots with the offscreen Qt platform.

The images are the real clock widgets composited on a desktop-like background,
so the translucent frame stays visible in the PNG.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _config(cities: list[dict], theme: str = "black") -> dict:
    from worldclocks.config import normalize_config

    return normalize_config(
        {
            "window": {
                "opacity": 0.9,
                "always_on_top": True,
                "snap_bottom_right": False,
                "scale": 1.0,
                "width": 640,
                "height": 86,
                "x": 40,
                "y": 40,
                "click_through": False,
                "lock_position": False,
            },
            "display": {
                "show_seconds": False,
                "show_date": False,
                "show_utc_offset": False,
                "show_difference": False,
                "show_day_night": True,
                "show_dst_notice": False,
                "use_24h": True,
                "font_family": "Segoe UI",
                "font_size_city": 11,
                "font_size_time": 22,
                "theme": theme,
            },
            "cities": cities,
        }
    )


def _wallpaper(width: int, height: int):
    from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap

    pixmap = QPixmap(width, height)
    painter = QPainter(pixmap)
    gradient = QLinearGradient(0, 0, width, height)
    gradient.setColorAt(0, QColor("#1c2430"))
    gradient.setColorAt(1, QColor("#3d4c63"))
    painter.fillRect(pixmap.rect(), gradient)
    painter.setPen(QColor(255, 255, 255, 28))
    for x in range(0, width, 48):
        painter.drawLine(x, 0, x, height)
    painter.end()
    pixmap.setDevicePixelRatio(1)
    return pixmap


def _composite(widget, padding: int = 28):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QImage, QPainter

    widget.grab()  # force a layout pass on the offscreen platform
    image = QImage(widget.size(), QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    widget.render(image)
    canvas = _wallpaper(image.width() + padding * 2, image.height() + padding * 2)
    painter = QPainter(canvas)
    painter.drawImage(QPoint(padding, padding), image)
    painter.end()
    return canvas


def main() -> int:
    from PySide6.QtWidgets import QApplication

    import worldclocks.config as config
    from worldclocks.manager import ClockManager

    shots = ROOT / "docs" / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    target = shots / ".render-config.json"
    config.config_path = lambda: str(target)  # type: ignore[method-assign]

    app = QApplication.instance() or QApplication([])
    line = _config(
        [
            {"label": "Tokyo", "timezone": "Asia/Tokyo", "placement": "line", "enabled": True},
            {"label": "London", "timezone": "Europe/London", "placement": "line", "enabled": True},
            {"label": "New York", "timezone": "America/New_York", "placement": "line", "enabled": True},
        ]
    )
    manager = ClockManager(app, line, autostart=_disabled_autostart())
    window = manager.line_window
    assert window is not None
    window.resize(max(window.minimumWidth(), 620), max(window.minimumHeight(), 92))
    window.clamp_into_view()
    app.processEvents()
    _composite(window).save(str(shots / "line-window.png"))

    manager.shutdown()
    app.processEvents()

    floating_cfg = _config(
        [
            {
                "label": "Warsaw",
                "timezone": "Europe/Warsaw",
                "placement": "window",
                "enabled": True,
                "custom_label": "Warszawa",
            }
        ]
    )
    floating_cfg["display"]["show_date"] = True
    floating_cfg["display"]["show_utc_offset"] = True
    floating_cfg["display"]["show_difference"] = True
    floating = ClockManager(app, floating_cfg, autostart=_disabled_autostart())
    clock = next(iter(floating.detached_windows.values()))
    clock.resize(max(clock.minimumWidth(), 180), max(clock.minimumHeight(), 96))
    app.processEvents()
    _composite(clock, padding=36).save(str(shots / "floating-clock.png"))
    floating.shutdown()
    app.processEvents()
    if target.exists():
        target.unlink()
    return 0


def _disabled_autostart():
    from worldclocks.autostart import AutostartController, MemoryAutostartStore

    return AutostartController(MemoryAutostartStore(), "unused", supported=False)


if __name__ == "__main__":
    raise SystemExit(main())
