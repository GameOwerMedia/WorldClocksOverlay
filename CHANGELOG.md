# Changelog

## 0.2.0

A stability release. The overlay is a package, bad configuration no longer stops startup, and windows stay on a connected monitor.

### Fixed

- Separate clocks for cities late in the list (Suva, Chatham, and the rest) are cascaded inside the screen instead of being offset by their index in the full city list.
- Invalid values such as `"scale": "abc"` or `"width": null` are coerced to defaults. Startup no longer dies on them, including in the windowed executable.
- A truncated or invalid `config.json` is copied to `config.json.bad-<timestamp>` and replaced with the defaults. The file is read as UTF-8 with a BOM, so a Notepad save still loads.
- Unexpected exceptions are written to `worldclocks.log` and shown in a dialog. A windowed build has no console.
- City search ignores diacritics and aliases. `sao` matches São Paulo and `warszawa` matches Warsaw.
- **Apply** in the city list closes the dialog.
- The tray menu has a parent widget. The tray icon is shown only when `isSystemTrayAvailable()` is true. Without a tray, closing the bar quits so the process is not stranded.
- Clocks no longer raise themselves when they lose activation, which had been covering their own menus. Always-on-top remains the window flag.
- `uninstall.bat` removes the executable, build output, and the Run value, and leaves `config.json` and `dist\config.json` in place.
- The refresh timer waits for the next second, or the next minute when seconds are hidden. It does not spin.
- Saved positions that miss every monitor, including after a monitor is unplugged, are pulled back onto a screen. Window sizes are capped so a bad value cannot request a multi-thousand-pixel window.
- Click-through cannot be enabled when the tray is unavailable.

### Added

- Package layout under `worldclocks/`, with `pyproject.toml`, type hints, ruff, and pytest (pytest-qt, offscreen).
- GitHub Actions: Linux tests, and a Windows job for lint, tests, and a PyInstaller smoke build.
- Settings dialog: dark, light, and custom themes, opacity, font, 12/24-hour time, seconds, date, UTC offset, difference from local time, day/night, and a daylight-saving notice.
- Lock position, click-through, per-clock labels, drag-to-reorder on the bar, and up/down in the city list.
- Export and import of the configuration.
- Optional global show/hide shortcut on Windows, off by default, using `RegisterHotKey` rather than a keyboard hook.
- Optional version check, off by default. No network unless you enable it or press Check now.
- `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, and issue and pull request templates.
- Regenerated screenshots of the bar and a floating clock.

### Kept from the previous fix set

- Snap-to-corner stays on until you drag. An off-screen saved position snaps back. Wheel scaling resizes the window with the font.
- A configuration that explicitly turns every city off stays off. A configuration with no placements yet enables the system time zone.
- 12-hour times always include AM/PM.
- **Start with Windows** writes `HKCU\...\Run` value `WorldClockOverlay` in the 64-bit view. The built executable registers its own path. A source run prefers `pythonw.exe`.
- One instance at a time.
- Configuration saves replace the file atomically.
- The PyInstaller build collects `tzdata` and does not overwrite an existing `dist\config.json`.

## 0.1.0

First public release: transparent bar and floating clocks, city search, tray icon, themes, and a single-file Windows build.
