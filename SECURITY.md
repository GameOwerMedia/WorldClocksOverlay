# Security

World Clock Overlay is a local desktop program. The defaults are chosen so a failure is a dialog and a log line, not a stuck keyboard, a tight timer, or a surprise network call.

## What it touches

- **Files.** `config.json` and `worldclocks.log` next to the executable (or next to the source tree). A damaged configuration is copied to `config.json.bad-<timestamp>` before it is replaced. Saves write a temporary file in that same directory and replace the destination.
- **Registry.** Only if you turn on **Start with Windows**: one string value, `WorldClockOverlay`, under `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, in the 64-bit view. Nothing is written to `HKLM`. `uninstall.bat` deletes that value.
- **Hotkey.** Only if you enable the shortcut. Windows `RegisterHotKey` for a combination that includes Ctrl or Alt. There is no low-level keyboard hook. The registration is removed on exit and when you turn the shortcut off. If Windows rejects it, the clocks keep running.
- **Network.** None, unless you enable **Check for a new version** or press **Check for updates now**. That is a single GET to `https://api.github.com/repos/GameOwerMedia/WorldClocksOverlay/releases/latest`, with redirects refused and a four-second timeout. A failure is logged and ignored.
- **Process.** One instance, using a local socket. The tray icon is created only when the system reports a tray.

## Reporting

Please do not file a public issue for a vulnerability. Use GitHub private vulnerability reporting on [GameOwerMedia/WorldClocksOverlay](https://github.com/GameOwerMedia/WorldClocksOverlay). Include the version from `worldclocks/__init__.py`, whether you ran the executable or `python app.py`, and the relevant lines of `worldclocks.log` with any city names or paths you do not want to share removed.

There is no bug bounty.
