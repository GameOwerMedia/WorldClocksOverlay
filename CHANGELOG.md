# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Frameless overlays ignore maximize, so the bar and a separate clock cannot cover the desktop.
- Resize works from every edge and every corner, and it stops at the card minimum and at the screen.
- A bar with more clocks than fit scrolls sideways instead of overlapping the cards. Labels elide when the card is narrower than the text.
- Showing the clocks does not call `raise()` on the offscreen platform, which only warned and did not restack.
- A missing time zone keeps the `TZ ERR` text after the card refits its font.
- A move past the platform's coordinate limit is clamped before Qt applies it, so Windows does not warn and leave the window at 32767.
- When Segoe UI is not installed, the card uses another installed family. If none of the known families exist, it keeps Qt's default instead of naming a generic family such as `Sans Serif`.
- Settings and the city list use the same 8px spacing as the cards, and they have a minimum size so the form cannot collapse.

### Added

- GUI tests for open and close, the tray, minimize and restore, resize, clamp, a lost monitor, `QT_SCALE_FACTOR` 1, 1.5 and 2, layout switching, and geometry across a restart. A Qt warning or an application error fails the test.
- CI jobs that run those tests under xvfb on Ubuntu and on the Windows desktop, and upload a `grab()` of each window state. The Qt library install skips package names the Ubuntu release does not have.

## [0.2.0] - 2026-12-10

### Fixed

- Separate clocks for cities late in the list are cascaded inside the screen instead of being offset by their index in the full city list.
- Invalid values such as `"scale": "abc"` or `"width": null` are coerced to defaults.
- A truncated or invalid `config.json` is copied to `config.json.bad-<timestamp>` and replaced with the defaults. The file is read as UTF-8 with a BOM.
- Unexpected exceptions are written to `worldclocks.log` and shown in a dialog.
- City search ignores diacritics and aliases.
- **Apply** in the city list closes the dialog.
- The tray menu has a parent. The icon is shown only when a tray is available. Without a tray, closing the bar quits.
- Clocks no longer raise themselves when they lose activation.
- `uninstall.bat` removes the executable, build output, and the Run value, and leaves both configuration files.
- The refresh timer waits for the next second, or the next minute when seconds are hidden.
- Saved positions that miss every monitor are pulled back onto a screen.
- Click-through cannot be enabled when the tray is unavailable.
- The packaging test opens `tiny_zone.exe` on Windows.

### Added

- Package layout under `worldclocks/`, with type hints, ruff, and pytest.
- Settings for theme, opacity, font, 12/24-hour time, seconds, date, UTC offset, local difference, day/night, and a daylight-saving notice.
- Lock position, click-through, per-clock labels, drag-to-reorder, and configuration import and export.
- Optional Windows shortcut via `RegisterHotKey`, off by default. No keyboard hook.
- Optional release check, off by default.
- `CITATION.cff`, `CODE_OF_CONDUCT.md`, an architecture diagram, and pinned dependencies.
- Continuous integration on Ubuntu, Windows, and macOS for Python 3.11 and 3.12. The windowed build runs on Windows with Python 3.12.
- Snap-to-corner persistence, wheel scaling, an all-off city list, locale-independent AM/PM, atomic saves, optional Start with Windows, a single-instance lock, bundled `tzdata`, and a build that does not overwrite `dist\config.json`.

## [0.1.0] - 2026-03-11

### Added

- First public release: a translucent bar and floating clocks, city search, a tray icon, two themes, and a single-file Windows build.
