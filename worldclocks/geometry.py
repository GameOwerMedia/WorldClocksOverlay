"""Screen geometry helpers that do not depend on a live window.

Qt's ``QRect.right()`` and ``bottom()`` are inclusive. ``ScreenRect.right``
matches that so snap math stays the same as the previous overlay.
"""

from __future__ import annotations

from dataclasses import dataclass

MARGIN = 14
CASCADE_STEP_X = 28
CASCADE_STEP_Y = 6


@dataclass(frozen=True)
class ScreenRect:
    x: int
    y: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.x + self.width - 1

    @property
    def bottom(self) -> int:
        return self.y + self.height - 1

    def intersects(self, x: int, y: int, width: int, height: int) -> bool:
        width = max(1, width)
        height = max(1, height)
        return not (
            x + width <= self.x
            or self.x + self.width <= x
            or y + height <= self.y
            or self.y + self.height <= y
        )

    def contains_point(self, px: int, py: int) -> bool:
        return self.x <= px < self.x + self.width and self.y <= py < self.y + self.height


def rect_is_visible(x: int, y: int, width: int, height: int, screens: list[ScreenRect]) -> bool:
    return any(screen.intersects(x, y, width, height) for screen in screens)


def screen_for_point(px: int, py: int, screens: list[ScreenRect]) -> ScreenRect | None:
    for screen in screens:
        if screen.contains_point(px, py):
            return screen
    return None


def nearest_screen(x: int, y: int, width: int, height: int, screens: list[ScreenRect]) -> ScreenRect:
    cx = x + max(1, width) / 2
    cy = y + max(1, height) / 2

    def distance(screen: ScreenRect) -> float:
        sx = screen.x + screen.width / 2
        sy = screen.y + screen.height / 2
        return (cx - sx) ** 2 + (cy - sy) ** 2

    return min(screens, key=distance)


def fit_inside(
    x: int,
    y: int,
    width: int,
    height: int,
    screen: ScreenRect,
    margin: int = MARGIN,
) -> tuple[int, int]:
    """Pull a window fully onto ``screen`` when it does not already intersect one."""
    width = max(1, width)
    height = max(1, height)
    margin = max(0, min(margin, max(0, (screen.width - 1) // 10), max(0, (screen.height - 1) // 10)))
    min_x = screen.x if width + margin >= screen.width else screen.x + margin
    min_y = screen.y if height + margin >= screen.height else screen.y + margin
    max_x = screen.x + max(0, screen.width - width - margin)
    max_y = screen.y + max(0, screen.height - height - margin)
    if min_x > max_x:
        min_x = max_x = screen.x
    if min_y > max_y:
        min_y = max_y = screen.y
    return _between(x, min_x, max_x), _between(y, min_y, max_y)


def clamp_position(
    x: int,
    y: int,
    width: int,
    height: int,
    screens: list[ScreenRect],
    margin: int = MARGIN,
) -> tuple[int, int]:
    """Leave a visible window where it is. Move one that misses every screen."""
    if not screens:
        return x, y
    if rect_is_visible(x, y, width, height, screens):
        return x, y
    target = nearest_screen(x, y, width, height, screens)
    return fit_inside(x, y, width, height, target, margin)


def snap_bottom_right(
    width: int,
    height: int,
    screen: ScreenRect,
    margin: int = MARGIN,
) -> tuple[int, int]:
    x = screen.right - width - margin
    y = screen.bottom - height - margin
    return fit_inside(x, y, width, height, screen, margin)


def cascade_bottom_right(
    width: int,
    height: int,
    screen: ScreenRect,
    index: int,
    margin: int = MARGIN,
    step_x: int = CASCADE_STEP_X,
    step_y: int = CASCADE_STEP_Y,
) -> tuple[int, int]:
    """Stack a detached clock inside the screen.

    The index wraps across the usable area. A city late in the full list can
    never be pushed off the monitor.
    """
    index = max(0, index)
    step_x = max(1, step_x)
    step_y = max(1, step_y)
    inner_w = max(step_x, screen.width - width - (2 * margin))
    inner_h = max(step_y, screen.height - height - (2 * margin))
    columns = max(1, inner_w // step_x)
    rows = max(1, inner_h // step_y)
    slot = index % (columns * rows)
    column = slot % columns
    row = slot // columns
    x = screen.right - width - margin - (column * step_x)
    y = screen.bottom - height - margin - (row * step_y)
    return fit_inside(x, y, width, height, screen, margin)


def _between(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))
