# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
