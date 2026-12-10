"""Optional Start with Windows entry in the current user's Run key.

The value lives in ``HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run``
under the name ``WorldClockOverlay``, in the 64-bit registry view. A 32-bit
Python would otherwise be redirected to ``Wow6432Node``, which Windows does
not read at sign-in. ``uninstall.bat`` deletes this same value. Nothing is
written until the user turns the option on, and the choice is not stored in
``config.json``.
"""

from __future__ import annotations

import os
import sys

AUTOSTART_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
AUTOSTART_RUN_VALUE = "WorldClockOverlay"
AUTOSTART_ACTION_TEXT = "Start with Windows"
_KEY_WOW64_64KEY = 0x0100


def _normalize_launch_path(path: str) -> str:
    if os.path.isabs(path):
        return os.path.abspath(path) if sys.platform == "win32" else path
    if len(path) >= 3 and path[1] == ":" and path[2] in "\\/":
        return path
    if path.startswith("\\\\"):
        return path
    return os.path.abspath(path)


def _quote_windows_arg(value: str) -> str:
    return '"' + value.replace('"', '\\"') + '"'


def _prefer_pythonw(executable: str) -> str:
    executable = _normalize_launch_path(executable)
    name = os.path.basename(executable).lower()
    if name.startswith("python") and name.endswith(".exe") and not name.startswith("pythonw"):
        candidate = os.path.join(os.path.dirname(executable), "pythonw.exe")
        if os.path.isfile(candidate):
            return candidate
    return executable


def autostart_launch_command(*, frozen: bool, executable: str, script_path: str) -> str:
    """Command stored in the HKCU Run key for this process."""
    if frozen:
        return _quote_windows_arg(_normalize_launch_path(executable))
    interpreter = _prefer_pythonw(executable)
    script = _normalize_launch_path(script_path)
    return f"{_quote_windows_arg(interpreter)} {_quote_windows_arg(script)}"


def current_autostart_command() -> str:
    from worldclocks.paths import app_base_dir

    script = app_base_dir() / "app.py"
    return autostart_launch_command(
        frozen=bool(getattr(sys, "frozen", False)),
        executable=sys.executable,
        script_path=str(script),
    )


class MemoryAutostartStore:
    def __init__(self, value: str | None = None):
        self.value = value

    def read(self) -> str | None:
        return self.value

    def write(self, command: str) -> None:
        self.value = command

    def delete(self) -> None:
        self.value = None


class UnsupportedAutostartStore:
    def read(self) -> str | None:
        return None

    def write(self, command: str) -> None:
        raise OSError("Start with Windows is only available on Windows.")

    def delete(self) -> None:
        raise OSError("Start with Windows is only available on Windows.")


class WinregAutostartStore:
    def _access(self, write: bool) -> int:
        import winreg

        base = winreg.KEY_SET_VALUE if write else winreg.KEY_READ
        wow64 = getattr(winreg, "KEY_WOW64_64KEY", _KEY_WOW64_64KEY)
        return base | wow64

    def read(self) -> str | None:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_RUN_KEY, 0, self._access(False)) as key:
                value, _regtype = winreg.QueryValueEx(key, AUTOSTART_RUN_VALUE)
        except FileNotFoundError:
            return None
        except OSError:
            return None
        text = str(value).strip() if value is not None else ""
        return text or None

    def write(self, command: str) -> None:
        import winreg

        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, AUTOSTART_RUN_KEY, 0, self._access(True)) as key:
            winreg.SetValueEx(key, AUTOSTART_RUN_VALUE, 0, winreg.REG_SZ, command)

    def delete(self) -> None:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_RUN_KEY, 0, self._access(True)) as key:
                winreg.DeleteValue(key, AUTOSTART_RUN_VALUE)
        except FileNotFoundError:
            return


class AutostartController:
    def __init__(self, store, command: str, supported: bool = True):
        self.store = store
        self.command = command
        self.supported = supported

    def is_enabled(self) -> bool:
        if not self.supported:
            return False
        return bool(self.store.read())

    def set_enabled(self, enabled: bool) -> None:
        if enabled:
            self.store.write(self.command)
        else:
            self.store.delete()

    def tooltip(self) -> str:
        if not self.supported:
            return "Start with Windows is only available on Windows."
        current = self.store.read()
        if current and current != self.command:
            return f"Currently registered as: {current}"
        return "Launch this program when you sign in to Windows."


def default_autostart_controller() -> AutostartController:
    command = current_autostart_command()
    if sys.platform == "win32":
        return AutostartController(WinregAutostartStore(), command, supported=True)
    return AutostartController(UnsupportedAutostartStore(), command, supported=False)
