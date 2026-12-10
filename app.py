"""Launch World Clock Overlay.

PyInstaller, ``python app.py``, and the Windows batch scripts use this file.
"""

from __future__ import annotations

from worldclocks.main import main

if __name__ == "__main__":
    raise SystemExit(main())
