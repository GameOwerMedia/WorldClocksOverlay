"""Optional check against the project's GitHub releases.

Nothing is contacted unless the user opts in, or presses Check now.
Redirects are refused, the request times out, and a failure only writes a log
line.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable

from worldclocks import __version__
from worldclocks.logging_setup import get_logger

RELEASES_URL = "https://api.github.com/repos/GameOwerMedia/WorldClocksOverlay/releases/latest"
_TIMEOUT_SECONDS = 4.0


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        raise urllib.error.HTTPError(req.full_url, code, "redirects are disabled", headers, fp)


def parse_version(tag: str) -> tuple[int, ...]:
    numbers = re.findall(r"\d+", tag)
    return tuple(int(number) for number in numbers) or (0,)


def is_newer(remote: str, current: str = __version__) -> bool:
    return parse_version(remote) > parse_version(current)


def fetch_latest_tag(timeout: float = _TIMEOUT_SECONDS, url: str = RELEASES_URL) -> str | None:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"WorldClockOverlay/{__version__}",
            "Accept": "application/vnd.github+json",
        },
        method="GET",
    )
    opener = urllib.request.build_opener(_RejectRedirects)
    with opener.open(request, timeout=timeout) as response:
        if getattr(response, "status", 200) != 200:
            return None
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict):
        return None
    tag = payload.get("tag_name")
    if not isinstance(tag, str):
        return None
    text = tag.strip()
    if not text or len(text) > 40:
        return None
    return text


def check_for_newer_version(timeout: float = _TIMEOUT_SECONDS) -> str | None:
    """Return a newer tag, or None when current, unreachable, or opted out by the caller."""
    try:
        tag = fetch_latest_tag(timeout=timeout)
    except Exception as exc:
        get_logger().info("version check did not complete: %s", type(exc).__name__)
        return None
    if tag and is_newer(tag):
        return tag
    return None


def schedule_version_check(on_result: Callable[[str | None], None]) -> None:
    """Run the request on a daemon thread and deliver the tag on the Qt thread."""
    import threading

    from PySide6.QtCore import QObject, Qt, Signal

    class _Bridge(QObject):
        finished = Signal(str)

    bridge = _Bridge()

    def _deliver(tag: str) -> None:
        on_result(tag or None)

    bridge.finished.connect(_deliver, Qt.ConnectionType.QueuedConnection)
    bridges = getattr(schedule_version_check, "_bridges", None)
    if bridges is None:
        bridges = []
        schedule_version_check._bridges = bridges  # type: ignore[attr-defined]
    bridges.append(bridge)

    def _work() -> None:
        found = check_for_newer_version() or ""
        try:
            bridge.finished.emit(found)
        except RuntimeError:
            return

    threading.Thread(target=_work, name="worldclocks-update", daemon=True).start()
