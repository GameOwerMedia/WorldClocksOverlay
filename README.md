<p align="center">
  <img src="assets/hero.svg" alt="Three clock cards: Tokyo 14:05, London 05:05, New York 00:05" width="720">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <a href="https://github.com/GameOwerMedia/WorldClocksOverlay/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/GameOwerMedia/WorldClocksOverlay/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.11 and 3.12" src="https://img.shields.io/badge/python-3.11%20%7C%203.12-3776ab.svg">
</p>

World Clock Overlay is a frameless translucent window that shows civil time in cities you select.

Polish: [README.pl.md](README.pl.md).

## Abstract

People who work across time zones otherwise open a browser, a phone, or the Windows calendar flyout. This program draws the selected cities in one horizontal bar, in separate windows, or both, and keeps that choice in a JSON file next to the executable. Times come from the IANA time zone database shipped inside the process. The window stays above other windows by a normal window flag. The program does not contact the network unless the user turns the release check on.

## Method

`app.py` starts `worldclocks`. One manager owns the configuration, a single timer, the bar, any separate city windows, and the tray icon. Each visible city is a card. The timer waits until the next second when seconds are shown, and until the next minute otherwise. Window positions are saved after a short debounce by writing a temporary file in the same directory and replacing `config.json`. A position that does not intersect any connected monitor is moved onto the nearest one. Separate clocks cascade inside that monitor and wrap, so a city's index in the full list cannot push it off the screen.

<p align="center">
  <img src="assets/architecture.svg" alt="Diagram: app.py calls worldclocks, which reads config.json and drives clocks, windows, the tray, the optional Run key, and an optional release check" width="720">
</p>

Figure 1. Components of this package. The release check is not started unless `updates.check` is true or the user presses **Check for updates now**.

The always-on-top behavior is `WindowStaysOnTopHint`. The windows do not call `raise()` when they lose activation, because that covered their own menus. **Start with Windows** writes one `REG_SZ` value, `WorldClockOverlay`, under `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` in the 64-bit registry view. The global shortcut, off by default, uses `RegisterHotKey` and requires Ctrl or Alt. A low-level keyboard hook is not installed.

## Usage

Requirements for a source run: Windows or another system with Qt, and Python 3.11 or 3.12. Continuous integration runs the suite on both versions. See [Evaluation](#evaluation).

### Install from a checkout

```bat
git clone https://github.com/GameOwerMedia/WorldClocksOverlay
cd WorldClocksOverlay
install.bat
```

`install.bat` creates `.venv`, installs the pinned dependencies in `requirements.txt`, installs PyInstaller 6.22.3, and builds one windowed executable. The build collects the `tzdata` package because Windows has no system zoneinfo database. A default `config.json` is copied beside the executable only when that file is absent:

```text
dist\WorldClockOverlay.exe
dist\config.json
```

A later build leaves an existing `dist\config.json` in place. To run the checkout without building, use `run_dev.bat` or `python app.py`.

A tagged binary download is not part of this repository yet. When one is published on the [releases page](https://github.com/GameOwerMedia/WorldClocksOverlay/releases), keep `WorldClockOverlay.exe` and `config.json` in the same folder.

### Quick start

1. Start `dist\WorldClockOverlay.exe`. The shipped file shows Tokyo, London, and New York on the bar, in the bottom-right corner, until the bar is dragged. A file that has never set `placement` enables the city whose zone matches the system zone.
2. Right-click a clock or the tray icon and choose **Add or remove clocks...**. Set each city to **Off**, **Line window**, or **Separate window**, then **Apply**. Apply closes the list.
3. Drag the windows. The file is saved on its own.
4. Open **Settings...** for theme, opacity, font, extra text, lock, click-through, the shortcut, and import or export.

| Input | Action |
|---|---|
| Drag | Move, unless position is locked |
| Mouse wheel | Scale, unless position is locked |
| Edges and the corner grip | Resize, unless position is locked. Maximize is ignored |
| Card handle on the bar | Reorder |
| Right click | Context menu |
| Tray click | Show or hide every clock |

Closing a separate clock turns that city off. Closing the bar hides it when a tray is available. If the tray is not available, closing the bar quits. A bar with more clocks than fit scrolls sideways, and a narrow card elides its labels. Maximize is ignored so the frameless overlay does not cover the desktop.

### Configuration

The full field list is [docs/configuration.md](docs/configuration.md). Defaults that matter for a first run:

| Key | Default |
|---|---|
| `window.opacity` | `0.82` |
| `window.always_on_top` | `true` |
| `display.use_24h` | `true` |
| `display.theme` | `"black"` |
| `hotkey.enabled` | `false` |
| `updates.check` | `false` |
| `cities` | 105 entries in the shipped file. Tokyo, London, and New York are on the bar |

### FAQ

**Does it need the internet?** No. The only optional request is the release check.

**Does it start with Windows?** Only after **Start with Windows** is turned on. That is one `HKCU` Run value. It is not stored in `config.json`.

**Is it part of the taskbar?** No. The clocks are ordinary top-level windows.

## Evaluation

The automated suite checks behavior that the sections above state: locale-independent 12-hour text, the 105 shipped zone names, search folding, coercion of invalid numbers, recovery of a truncated file, snap and off-screen placement, the city dialog, the tray menu parent, resize from every edge, and a one-file build that contains `tzdata`. `tests/test_gui_exhaustive.py` and `tests/test_gui_windows.py` fail the test if Qt logs a warning or the app logs an error, and they write a `grab()` of each window state. The same Qt-warning rule applies to the rest of the suite.

Reproduce the suite from a checkout, after `python -m pip install -r requirements-dev.txt`:

```bash
python -m ruff check .
QT_QPA_PLATFORM=offscreen python -m pytest
```

On Windows the same commands are `python -m ruff check .` and `python -m pytest`. The matrix jobs set the offscreen platform. Two extra jobs run the GUI tests on a real platform and upload the grabs: Ubuntu under `xvfb-run` with `QT_QPA_PLATFORM=xcb`, and `windows-latest` with `QT_QPA_PLATFORM=windows`. `python app.py --self-test` loads the configuration and one time zone and exits before opening a window.

The shipped city list length, 105, is the length of `cities` in `config.json`. `tests/test_logic.py` asserts that length and that each `timezone` constructs a `ZoneInfo`.

Not measured here: frame time, memory, a second physical monitor, the sign-in Run key, or a pixel-level match of the documentation screenshots. CI builds `WorldClockOverlay.exe` on `windows-latest` with Python 3.12 and runs `--self-test`. The GUI jobs click the windows through Qt test events and store `grab()` images as artifacts. They still use one screen.

## Reproducibility

Runtime dependencies are pinned in `requirements.txt` (`PySide6==6.12.1`, `tzdata==2026.6`). Development tools are pinned in `requirements-dev.txt`. The Windows build installs `pyinstaller==6.22.3`. There is no random sampling in the clock path. The timer follows the system clock.

Regenerate both screenshots from the widgets:

```bash
QT_QPA_PLATFORM=offscreen python scripts/render_screenshots.py
```

The script builds the bar (Tokyo, London, New York, day/night mark on) and one floating card (Warsaw, custom label Warszawa, date, UTC offset, and local difference on). It renders those widgets with Qt's offscreen platform and composites them on a generated gradient. No image editor is used afterwards. The files in `docs/screenshots/` were produced that way on 2026-12-10 with the machine zone set to UTC, which is why the bar reads 14:05, 05:05, and 00:05. Running the script at another moment changes the times. On a machine without Segoe UI, Qt substitutes another family, so a regenerated image can differ in glyph shape. The script writes a scratch `config.json` under `docs/screenshots/` and deletes it.

<p align="center">
  <img src="docs/screenshots/line-window.png" alt="Rendered bar: Tokyo 14:05 with a day mark, London 05:05 and New York 00:05 with night marks" width="640">
</p>

Figure 2. Bar rendered by `scripts/render_screenshots.py` on 2026-12-10, UTC. Not a photograph of a Windows desktop.

<p align="center">
  <img src="docs/screenshots/floating-clock.png" alt="Rendered floating card labeled WARSZAWA, 06:05, 10 Dec, UTC+1, +1h" width="280">
</p>

Figure 3. Separate clock from the same script and the same UTC session. The `+1h` line is the difference from the machine zone.

## Limitations and threat model

- Windows is the only system with batch files, a Run-key autostart, a global shortcut, and a windowed executable. `python app.py` is plain PySide6. The matrix tests Ubuntu and macOS with the offscreen platform. The GUI jobs use xvfb and the Windows desktop, still with one screen. A removed monitor is simulated by moving a window off that screen and running the same clamp the `screenRemoved` handler uses.
- Maximize is ignored. The overlay keeps the size you set. `QT_SCALE_FACTOR` values 1, 1.5, and 2 are checked by launching the clock window in a short offscreen process. The Windows desktop job does not change the runner's DPI.
- On macOS with the offscreen plugin, Qt may log that its generic family `Sans Serif` is missing. The tests do not fail on that one line. A warning for any other missing family still fails.
- Click-through is refused when Qt reports that no tray is available, so the windows cannot become unclickable with no remaining control.
- A damaged `config.json` is replaced after a copy is saved beside it. The program does not try to repair partial JSON.
- The log file `worldclocks.log` grows until it passes 512 KiB, then the oldest half is dropped. It can contain exception text and file paths.
- The optional release check is one GET to `https://api.github.com/repos/GameOwerMedia/WorldClocksOverlay/releases/latest`, with redirects refused and a four-second timeout. A failure is logged and ignored. Nothing else opens a socket to the network.
- The shortcut is process-local `RegisterHotKey`. It is removed on exit and when the option is turned off. If Windows rejects it, the clocks keep running.
- Autostart is a single per-user Run value. The program does not write `HKLM` and does not install a service.
- CI does not sign the executable and does not measure how it interacts with other always-on-top windows.

## Related work

- Civil time rules come from the [IANA time zone database](https://www.iana.org/time-zones/), read through [Python `zoneinfo`](https://docs.python.org/3/library/zoneinfo.html) and the [`tzdata`](https://pypi.org/project/tzdata/) package on platforms that do not ship the database.
- Windows can show extra clocks from the taskbar clock ([Windows support](https://support.microsoft.com/windows)). This program keeps the same information in a window that stays visible.
- [Rainmeter](https://www.rainmeter.net/) is a general desktop skin tool. People build clock skins with it. This repository is a single-purpose Qt window, not a skin host.

## Roadmap

No dates are attached to these items. They are not commitments.

- A signed installer, if a release process is added later.
- A documented pass on a machine with two monitors. The code clamps to `availableGeometry`, and CI only has the offscreen screen.
- No plan to add a keyboard hook, a background service, or a default network call.

## Citation

See [CITATION.cff](CITATION.cff). The version in that file matches `worldclocks.__version__`.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). Copyright (c) 2026 OverJK.
