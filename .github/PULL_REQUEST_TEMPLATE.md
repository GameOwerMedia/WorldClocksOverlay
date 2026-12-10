## Summary

<!-- What changed, and what a person at the desk will notice. -->

## Checks

- [ ] `python -m ruff check .`
- [ ] `QT_QPA_PLATFORM=offscreen python -m pytest`
- [ ] Windows: bar and a late city (Suva or Chatham) stay on a connected monitor, including after a monitor is unplugged
- [ ] Windows: a bad `config.json` (`"scale": "abc"`, and a file that is only `{`) starts, and the broken file is backed up
- [ ] Windows: Apply closes the city list; `sao` and `warszawa` find the cities
- [ ] Windows: the tray menu stays usable, Exit leaves no process, Start with Windows writes and removes the HKCU Run value
- [ ] Windows: `uninstall.bat` keeps `config.json`

## Notes

<!-- Anything CI cannot see: DPI, a real always-on-top stack, the global shortcut. -->
