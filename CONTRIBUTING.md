# Contributing

Thanks for looking at World Clock Overlay. The useful change is one that keeps the clocks from getting in the way of Windows: no busy loops, no focus fighting, no registry writes except the optional Run value, and no network unless the user asked.

## Setup

Python 3.11 or 3.12. Continuous integration runs the suite on Ubuntu, Windows, and macOS for both versions. The windowed executable is built on Windows with Python 3.12.

```bash
python -m pip install -r requirements-dev.txt
```

On Linux, Qt's offscreen platform needs the usual libraries (`libegl1`, `libgl1`, `libxkbcommon0`, and related XCB packages). Continuous integration installs them.

## Checks

```bash
python -m ruff check .
QT_QPA_PLATFORM=offscreen python -m pytest
```

`pytest-qt` drives the windows. Tests must not open a modal dialog that waits for a click, and they must not contact the network. The PyInstaller test in `tests/test_packaging.py` runs only when PyInstaller is installed.

`python app.py --self-test` loads the configuration and one time zone, then exits before creating a window.

Screenshots in `docs/screenshots/` come from the widgets themselves:

```bash
QT_QPA_PLATFORM=offscreen python scripts/render_screenshots.py
```

## Windows, by hand

CI builds the executable and runs `--self-test`. It does not sit at a real desktop. After a change to windows, the tray, autostart, or the hotkey, the checklist in the pull request is the remaining check:

- The bar and a late city such as Suva stay on the visible monitor, including with two monitors and after one is unplugged.
- A `config.json` with `"scale": "abc"` and a file that is just `{` both start, and the broken file is backed up.
- **Apply** closes the city list. `sao` and `warszawa` find the right cities.
- The tray menu is usable and is not covered by the clocks. **Exit** leaves no process behind.
- **Start with Windows** creates and removes `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` / `WorldClockOverlay`.
- `uninstall.bat` removes the executable and that Run value, and leaves `config.json` in place.
- With the shortcut enabled, `Ctrl+Alt+W` toggles the clocks. Disabling it, or exiting, releases the hotkey. If registration fails, the clocks still run.

## Scope

Prefer a small, tested behavior over a new window. Autostart stays a single `HKCU` Run value in the 64-bit view. Do not add a keyboard hook. Do not phone home from startup unless the existing opt-in check already covers it.

## Reports

Bugs and features go through the issue templates. Security reports follow [SECURITY.md](SECURITY.md).
