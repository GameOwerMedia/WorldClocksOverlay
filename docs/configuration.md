# Configuration reference

`config.json` sits next to the executable, or next to `app.py` when the program is started from a checkout. The reader accepts UTF-8 with or without a BOM. Every field below is coerced into the range in the table. A file that is not a JSON object is copied to `config.json.bad-<timestamp>` and replaced with the shipped defaults.

Close the program before editing the file by hand, or use **Reload config**.

The city list keeps at most 1000 objects. Entries that are not objects are dropped.

## Window

| Key | Default | Meaning |
|---|---|---|
| `window.opacity` | `0.82` | 0.2–1 |
| `window.always_on_top` | `true` | Set the always-on-top window flag. The windows do not raise themselves when they lose focus |
| `window.snap_bottom_right` | `true` | Keep the bar in the corner until it is dragged |
| `window.scale` | `1.0` | 0.6–2. The mouse wheel changes the same value |
| `window.width`, `window.height` | `240`, `64` | Saved bar size. The file in the repository uses a wider bar |
| `window.x`, `window.y` | `null` | Saved bar position. `null` means it has not been placed |
| `window.click_through` | `false` | Mouse input passes through the clocks. Refused when the tray is unavailable |
| `window.lock_position` | `false` | Ignore drag, wheel scaling, and the resize grip |

## Display

| Key | Default | Meaning |
|---|---|---|
| `display.show_seconds` | `false` | Show seconds. When false, the timer wakes on the next minute |
| `display.show_date` | `false` | Day and an English month abbreviation |
| `display.show_utc_offset` | `false` | For example `UTC+5:45` |
| `display.show_difference` | `false` | Difference from the local UTC offset, for example `+9h` |
| `display.show_day_night` | `false` | A day or night mark. Day is 07:00–19:00 in that city |
| `display.show_dst_notice` | `true` | `DST 8 Mar` when the zone's UTC offset changes within 14 days |
| `display.use_24h` | `true` | 24-hour clock. The 12-hour form always prints `AM` or `PM` |
| `display.font_family` | `"Segoe UI"` | Qt font family. A missing family is substituted by Qt |
| `display.font_size_city`, `display.font_size_time` | `11`, `20` | Sizes before `window.scale` |
| `display.theme` | `"black"` | `black`, `dark`, `white`, `light`, or `custom` |
| `display.custom_background`, `display.custom_text` | `#141414`, `#FFFFFF` | `#RRGGBB`, used when the theme is `custom` |

## Shortcut and updates

| Key | Default | Meaning |
|---|---|---|
| `hotkey.enabled` | `false` | Register the global shortcut. Windows only |
| `hotkey.sequence` | `"Ctrl+Alt+W"` | Ctrl and/or Alt, optional Shift, then one letter or digit |
| `updates.check` | `false` | After startup, one HTTPS GET for the latest GitHub release |

## Cities

| Field | Meaning |
|---|---|
| `label` | Name used when `custom_label` is empty |
| `custom_label` | Optional name, at most 40 characters |
| `timezone` | IANA name such as `Europe/Warsaw`. An unknown name shows `TZ ERR` on that card |
| `placement` | `off`, `line`, or `window` |
| `enabled` | Stored as false when `placement` is `off` |
| `order` | Sort key used by the bar and the city list |
| `window.width`, `window.height`, `window.scale` | Saved size of a separate clock |
| `window.x`, `window.y` | Saved position. `null` until the window has been placed |
| `window.snap_bottom_right` | That separate clock is still snapped to the corner |

Search aliases (for example `warszawa` for Warsaw) live in the program, not in this file. To add a city that is not on the shipped list, append an object with `label` and an IANA time zone name.
