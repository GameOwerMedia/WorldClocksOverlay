"""Optional global show/hide shortcut.

Windows receives the shortcut through ``RegisterHotKey``. This is not a
keyboard hook: a low-level hook that is not removed can make the keyboard
stop responding, so that API is never used. The shortcut is off unless the
user turns it on, it must include Ctrl or Alt, and a failure to register it
is reported without stopping the clocks.

Other platforms keep the setting stored and do nothing with it.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable

from worldclocks.logging_setup import get_logger

# MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_NOREPEAT
_MOD_ALT = 0x0001
_MOD_CONTROL = 0x0002
_MOD_SHIFT = 0x0004
_MOD_NOREPEAT = 0x4000
_WM_HOTKEY = 0x0312
_HOTKEY_ID = 0x5743
_SEQUENCE = re.compile(r"^(?:(?P<ctrl>Ctrl)\+)?(?:(?P<alt>Alt)\+)?(?:(?P<shift>Shift)\+)?(?P<key>[A-Z0-9])$")
DEFAULT_SEQUENCE = "Ctrl+Alt+W"


def canonical_hotkey(value: object) -> str | None:
    """Return a safe shortcut, or None when the text is empty or unsafe."""
    if not isinstance(value, str):
        return None
    text = value.strip().replace(" ", "").replace("Control", "Ctrl")
    if not text:
        return None
    titled = text.title()
    match = _SEQUENCE.match(titled)
    if match is None:
        return None
    if not match.group("ctrl") and not match.group("alt"):
        return None
    parts: list[str] = []
    if match.group("ctrl"):
        parts.append("Ctrl")
    if match.group("alt"):
        parts.append("Alt")
    if match.group("shift"):
        parts.append("Shift")
    parts.append(match.group("key"))
    return "+".join(parts)


def parse_hotkey(sequence: str) -> tuple[int, int] | None:
    """Return ``(modifiers, virtual_key)`` for ``RegisterHotKey``."""
    canonical = canonical_hotkey(sequence)
    if canonical is None:
        return None
    match = _SEQUENCE.match(canonical)
    if match is None:
        return None
    modifiers = _MOD_NOREPEAT
    if match.group("ctrl"):
        modifiers |= _MOD_CONTROL
    if match.group("alt"):
        modifiers |= _MOD_ALT
    if match.group("shift"):
        modifiers |= _MOD_SHIFT
    return modifiers, ord(match.group("key"))


class HotkeyManager:
    def __init__(self, on_trigger: Callable[[], None]):
        self._on_trigger = on_trigger
        self._filter = None
        self._registered = False

    @property
    def registered(self) -> bool:
        return self._registered

    def apply(self, enabled: bool, sequence: str) -> str | None:
        """Register the shortcut. The return value is an error message, if any."""
        self.clear()
        if not enabled:
            return None
        if sys.platform != "win32":
            return "A global shortcut is only available on Windows."
        parsed = parse_hotkey(sequence)
        if parsed is None:
            return "Use a shortcut that includes Ctrl or Alt, such as Ctrl+Alt+W."
        modifiers, virtual_key = parsed
        import ctypes

        user32 = ctypes.windll.user32
        if not user32.RegisterHotKey(None, _HOTKEY_ID, modifiers, virtual_key):
            error = ctypes.get_last_error()
            get_logger().warning("RegisterHotKey failed for %s (error %s)", sequence, error)
            return f"Could not register {sequence}. Another program may already use it."
        self._registered = True
        self._install_filter()
        get_logger().info("registered hotkey %s", sequence)
        return None

    def clear(self) -> None:
        if self._registered and sys.platform == "win32":
            import ctypes

            ctypes.windll.user32.UnregisterHotKey(None, _HOTKEY_ID)
            get_logger().info("unregistered hotkey")
        self._registered = False
        self._remove_filter()

    def _install_filter(self) -> None:
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is None:
            return
        self._filter = _HotkeyFilter(_HOTKEY_ID, self._on_trigger)
        app.installNativeEventFilter(self._filter)

    def _remove_filter(self) -> None:
        if self._filter is None:
            return
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is not None:
            app.removeNativeEventFilter(self._filter)
        self._filter = None


class _HotkeyFilter:
    """Native event filter created only after Qt has been imported."""

    def __new__(cls, hotkey_id: int, callback: Callable[[], None]):
        from PySide6.QtCore import QAbstractNativeEventFilter

        class _Filter(QAbstractNativeEventFilter):
            def __init__(self):
                super().__init__()
                self._hotkey_id = hotkey_id
                self._callback = callback

            def nativeEventFilter(self, event_type, message):  # noqa: N802 - Qt API
                try:
                    if not _is_hotkey_message(event_type, message, self._hotkey_id):
                        return False, 0
                    self._callback()
                except Exception:
                    get_logger().exception("hotkey event failed")
                return False, 0

        return _Filter()


def _is_hotkey_message(event_type, message, hotkey_id: int) -> bool:
    if sys.platform != "win32":
        return False
    kind = bytes(event_type).decode("ascii", "ignore") if not isinstance(event_type, str) else event_type
    if "windows" not in kind.lower():
        return False
    from ctypes import wintypes

    address = int(message)
    msg = wintypes.MSG.from_address(address)
    return msg.message == _WM_HOTKEY and int(msg.wParam) == hotkey_id
