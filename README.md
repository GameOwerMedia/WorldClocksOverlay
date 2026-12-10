<p align="center">
  <img src="docs/screenshots/line-window.png" alt="World Clock Overlay: Tokyo, London, and New York in a translucent strip" width="720">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="Windows" src="https://img.shields.io/badge/os-Windows-0078d4.svg">
  <img alt="Python 3.11 or newer" src="https://img.shields.io/badge/python-%E2%89%A53.11-3776ab.svg">
  <img alt="PySide6" src="https://img.shields.io/badge/UI-PySide6-41cd52.svg">
  <img alt="No network by default" src="https://img.shields.io/badge/network-off%20by%20default-brightgreen.svg">
</p>

**World Clock Overlay** is a transparent, frameless, always-on-top strip of clocks for Windows. Each city can sit in one shared bar, in its own floating window, or stay off. Positions, sizes, and the city list are remembered in `config.json` next to the program.

The overlay is built to fail softly. A bad or truncated configuration is repaired instead of taking the process down, windows are kept on a connected monitor, and nothing is sent over the network unless you opt in.

> Polska wersja: [README.pl.md](README.pl.md)

## Features

- One horizontal bar, separate floating clocks, or both. Turning every city off is remembered; the tray icon stays.
- Search across 105 cities. Matching ignores accents and common aliases, so `sao` finds São Paulo and `warszawa` finds Warsaw.
- Drag to move, scroll to scale, resize from the corner. The bar can be reordered by dragging a card's handle.
- Optional per-city label, 12-hour or 24-hour time, seconds, date, UTC offset, difference from your local clock, a day/night mark, and a short notice when daylight saving is near.
- Dark, light, and custom themes, with a configurable opacity and font.
- Lock position, and a click-through mode that is available only when the tray icon is present.
- Optional **Start with Windows**, a single-instance lock, and an optional global show/hide shortcut on Windows (`Ctrl+Alt+W` by default, off until you enable it).
- Export and import of `config.json`. An optional update check, off by default, that only runs when you ask.
- Offline time zones via Python `zoneinfo` and the bundled `tzdata` package.

<img src="docs/screenshots/floating-clock.png" alt="A separate Warsaw clock showing the date, UTC offset, and difference from local time" width="280">

## Install

Windows and Python 3.11 or newer. The `py` launcher is used to create the virtual environment.

### Release build

When a release is published on the [GitHub releases page](https://github.com/GameOwerMedia/WorldClocksOverlay/releases), download `WorldClockOverlay.exe` and the matching `config.json` and keep them in the same folder. The program reads and writes `config.json` beside the executable. It does not need a Python install.

### From source

```bat
git clone https://github.com/GameOwerMedia/WorldClocksOverlay
cd WorldClocksOverlay
install.bat
```

`install.bat` creates `.venv`, installs PySide6, tzdata, and PyInstaller, and builds one windowed executable. The build collects `tzdata` into the executable because Windows has no system time-zone database. A default `config.json` is copied next to the executable only when that file is not already there:

```text
dist\WorldClockOverlay.exe
dist\config.json
```

A later rebuild leaves an existing `dist\config.json` in place. To run from source without building, use `run_dev.bat` or `python app.py`.

## Quick start

1. Start `dist\WorldClockOverlay.exe`. The shipped configuration shows Tokyo, London, and New York in the bar, snapped to the bottom-right corner until you drag it. A configuration that has never chosen placements instead enables the city that matches your system time zone.
2. Right-click a clock, or the tray icon, and choose **Add or remove clocks...**. Set each city to **Off**, **Line window**, or **Separate window**, then **Apply**. Apply closes the list.
3. Drag the clocks where you want them. Changes are saved on their own.
4. Open **Settings...** for theme, opacity, font, extra text, lock, click-through, the shortcut, and import or export.
5. Optional: choose **Start with Windows** in the tray menu. The same command is used for the built `.exe` and for a source run.

## Controls

| Input | Action |
|---|---|
| Left click and drag | Move the window, unless position is locked |
| Mouse wheel | Scale up or down, unless position is locked |
| Corner grip | Resize, unless position is locked |
| Card handle (⋮⋮) on the bar | Drag sideways to reorder |
| Right click | Context menu |
| Tray icon click | Show or hide all clocks |
| Tray icon right click | Show, hide, clocks, settings, click-through, lock, start with Windows, exit |

Closing a separate clock turns that city off. Closing the bar hides it when the tray is available. If the tray is not available, closing the bar quits, so the process cannot be left with no way out.

## Settings

| Setting | Default | What it does |
|---|---|---|
| Theme | Dark (`black`) | `black` or `dark`, `white` or `light`, or `custom` |
| Custom colors | `#141414` / `#FFFFFF` | Background and text used when the theme is custom |
| Opacity | `0.82` | From 0.20 to 1 |
| Font and sizes | Segoe UI, 11 and 20 | Family name and the city and time sizes |
| 24-hour clock | on | Off uses a 12-hour clock with AM/PM, independent of the Windows region |
| Seconds | off | When off, the clocks refresh at the next minute instead of every second |
| Date, UTC offset, local difference | off | Extra line on each card |
| Day and night | off | Sun or moon after the city name, from 07:00 to 19:00 local |
| Daylight saving notice | on | Shows `DST 8 Mar` when that zone's offset changes within 14 days. The tooltip always carries the next change within a year |
| Always on top | on | The normal window flag. The clocks do not raise themselves when they lose focus |
| Lock position | off | Ignores drag, wheel scaling, and the resize grip |
| Click-through | off | Mouse clicks pass through the clocks. Refused when the tray is unavailable |
| Global shortcut | off, `Ctrl+Alt+W` | Windows only. Must include Ctrl or Alt. Registered with `RegisterHotKey`, not a keyboard hook |
| Check for a new version | off | One request to the GitHub releases API after startup, or when you press **Check for updates now** |

## How it works

1. **Configuration.** `config.json` lives next to the executable, or next to `app.py` when you run from source. The file is read as UTF-8 with a leading BOM accepted, because Notepad writes one. Every field is coerced into a safe range. A file that is not valid JSON is copied to `config.json.bad-<timestamp>` and replaced with the defaults. Saves replace the file atomically.
2. **Clocks.** Cities on the bar share one window. Each separate city gets its own frameless window. A single timer wakes on the next second, or the next minute when seconds are hidden.
3. **Placement.** Until you drag a window, it stays snapped to the bottom-right of the screen it is on. Separate clocks cascade inside that screen and wrap, so a city late in the list cannot be placed off the monitor. A saved position that misses every connected screen is brought back. Unplugging a monitor runs the same clamp once, after a short pause, not in a loop.
4. **Staying on top.** The windows set the always-on-top flag and do not call `raise()` when they deactivate, so their own menus stay usable.
5. **One instance.** A second launch shows a short notice and exits. The lock is a local socket, released when the process exits.
6. **Start with Windows.** One per-user value, `WorldClockOverlay`, under `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, in the 64-bit registry view. It is not stored in `config.json`. `uninstall.bat` deletes that value.
7. **Failures.** Unexpected exceptions are written to `worldclocks.log` beside the configuration and shown in a dialog. A windowed executable has no console, so the log is the place to look.

## Configuration reference

Close the app before editing by hand, or use **Reload config**. Unknown city entries are dropped when they are not objects. The city list is capped at 1000 entries.

| Key | Default | Meaning |
|---|---|---|
| `window.opacity` | `0.82` | 0.2–1 |
| `window.always_on_top` | `true` | Keep the clocks above other windows |
| `window.snap_bottom_right` | `true` | Corner placement until the window is dragged |
| `window.scale` | `1.0` | 0.6–2, also changed with the mouse wheel |
| `window.width`, `window.height` | `240`, `64` | Saved bar size. The shipped file uses a wider bar |
| `window.x`, `window.y` | `null` | Saved bar position. `null` means "not placed yet" |
| `window.click_through` | `false` | Pass mouse input through the clocks |
| `window.lock_position` | `false` | Ignore move, scale, and resize |
| `display.show_seconds` | `false` | Show seconds and tick every second |
| `display.show_date` | `false` | Day and English month abbreviation, for a stable width |
| `display.show_utc_offset` | `false` | For example `UTC+5:45` |
| `display.show_difference` | `false` | Difference from the local offset, for example `+9h` |
| `display.show_day_night` | `false` | Day or night glyph |
| `display.show_dst_notice` | `true` | Short notice in the 14 days before an offset change |
| `display.use_24h` | `true` | 24-hour clock |
| `display.font_family` | `"Segoe UI"` | Qt font family |
| `display.font_size_city`, `display.font_size_time` | `11`, `20` | Base sizes before scaling |
| `display.theme` | `"black"` | `black`, `dark`, `white`, `light`, or `custom` |
| `display.custom_background`, `display.custom_text` | `#141414`, `#FFFFFF` | `#RRGGBB` |
| `hotkey.enabled` | `false` | Register the global shortcut |
| `hotkey.sequence` | `"Ctrl+Alt+W"` | Ctrl and/or Alt, optional Shift, then one letter or digit |
| `updates.check` | `false` | Check GitHub releases after startup |
| `cities[]` | 105 cities | See below |

Each city:

| Field | Meaning |
|---|---|
| `label` | Name shown when `custom_label` is empty |
| `custom_label` | Optional name, up to 40 characters |
| `timezone` | IANA name such as `Europe/Warsaw`. An unknown name shows `TZ ERR` on that card |
| `placement` | `off`, `line`, or `window` |
| `enabled` | Derived from `placement`. `off` stores `false` |
| `order` | Sort key. The picker and the bar reorder this |
| `window.width`, `window.height`, `window.scale` | Saved size of a separate clock |
| `window.x`, `window.y` | Saved position. `null` until it has been placed |
| `window.snap_bottom_right` | That separate clock is still snapped |

To add a city that is not on the list, add an object with `label` and an IANA time zone. Aliases used by search live in the program, not in this file.

## Troubleshooting

**The program does not start and there is no console.** Open `worldclocks.log` next to the executable. A damaged `config.json` is renamed to `config.json.bad-<timestamp>` and a fresh file is written. You can copy cities back from the backup.

**A value in the file was nonsense** (`"scale": "abc"`, `"width": null`). That field is replaced with its default and the program starts. The repaired values are written the next time settings are saved.

**A clock used to open off the screen.** Separate clocks used to be offset by their index in the full city list. They are now cascaded inside the monitor. If a saved coordinate is still wrong, delete that city's `x` and `y` (set them to `null`) or choose **Snap to bottom-right**.

**Two copies were stacking.** A second start shows "already running" and exits. If a crash ever left a stale lock, the next start clears it.

**Start with Windows does nothing.** The value is `WorldClockOverlay` in `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`. A source run prefers `pythonw.exe` beside `python.exe` so a console does not open at sign-in. `uninstall.bat` removes the value.

**The clocks cannot be clicked.** Click-through is on. Turn it off from the tray menu or set `window.click_through` to `false` while the program is closed. The option cannot be enabled when Windows reports no tray.

**The shortcut does nothing.** It is off until you enable it, it is Windows-only, and another program may already own that combination. The failure is written to the log and the clocks keep running. A low-level keyboard hook is never installed.

**Times are wrong after a Windows time-zone update.** The executable carries its own `tzdata`. Rebuild, or run from source after `pip install -U tzdata`, to pick up new rules.

## Uninstall

`uninstall.bat` removes the Start with Windows value, `dist\WorldClockOverlay.exe`, the PyInstaller `build` directory, and spec files. It leaves both `config.json` and `dist\config.json` in place. Delete those yourself when you want the city list gone.

## Build

`build.bat` is the same PyInstaller command as `install.bat`:

```bat
python -m PyInstaller --noconfirm --onefile --windowed --name WorldClockOverlay --add-data "config.json;." --collect-all tzdata app.py
```

`python app.py --self-test` loads the configuration and one time zone and exits before opening a window. Continuous integration uses it after the Windows build.

## FAQ

**Does it need the internet?** No. The only optional request is the update check, and it stays off until you enable it or press **Check for updates now**. Redirects on that request are refused, and it times out after a few seconds.

**Does it start with Windows?** Only if you turn **Start with Windows** on. That writes one `HKCU` Run value. It does not write `HKLM` and it does not store the choice in `config.json`.

**Is it a taskbar extension?** No. The clocks are floating windows. They do not inject into Explorer.

**What if the tray is missing?** The clocks still run. Exit is on the clock menu. Click-through stays off so the windows cannot become unclickable with no tray left to recover them.

**Can I run it outside Windows?** `python app.py` is plain PySide6. Autostart, the global shortcut, and the batch files are Windows-only. Linux CI runs the tests with the offscreen Qt platform.

## Repository layout

| Path | Purpose |
|---|---|
| `app.py` | Entry point used by PyInstaller and the batch files |
| `worldclocks/` | Configuration, time and search, geometry, autostart, tray, and windows |
| `config.json` | Default configuration and the city list |
| `requirements.txt` | Runtime dependencies |
| `requirements-dev.txt` | Runtime dependencies plus pytest, pytest-qt, and ruff |
| `pyproject.toml` | Package metadata, ruff, and pytest |
| `install.bat`, `build.bat`, `run_dev.bat` | Windows setup, build, and source run |
| `uninstall.bat` | Remove the build and the Run value; keep configuration |
| `tests/` | Unit tests and offscreen Qt tests |
| `scripts/render_screenshots.py` | Regenerate the pictures in this README |
| `.github/workflows/ci.yml` | Linux tests, and Windows lint, tests, and a PyInstaller smoke build |
| `CHANGELOG.md` | Version history |
| `CONTRIBUTING.md` | How to test a change |
| `SECURITY.md` | What the program is allowed to touch |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please report vulnerabilities the way [SECURITY.md](SECURITY.md) describes, not in a public issue.

## License

[MIT](LICENSE)
