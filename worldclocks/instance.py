"""One running copy per user session.

``QLocalServer`` releases the name when the process exits. A crashed process
leaves a stale socket, which ``removeServer`` clears before we listen.
"""

from __future__ import annotations

import hashlib

from PySide6.QtNetwork import QAbstractSocket, QLocalServer, QLocalSocket

SINGLE_INSTANCE_NAME = "WorldClockOverlay"


def socket_name(name: str) -> str:
    """Socket name that fits a macOS ``sockaddr_un`` path.

    The temporary directory plus the socket name must stay under 104 bytes.
    The normal application name is already short and is kept as-is so a
    running copy is still recognized. Longer names, including test ids, are
    hashed.
    """
    if len(name) <= 24 and name.replace("-", "").replace("_", "").isalnum():
        return name
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:20]
    return f"wco-{digest}"


def claim_single_instance(name: str = SINGLE_INSTANCE_NAME) -> QLocalServer | None:
    """Return a listening server, or None when another instance is running.

    The caller must keep the returned server alive.
    """
    bound = socket_name(name)
    probe = QLocalSocket()
    probe.connectToServer(bound)
    if probe.waitForConnected(500):
        probe.disconnectFromServer()
        return None
    QLocalServer.removeServer(bound)
    server = QLocalServer()
    if server.listen(bound):
        return server
    if server.serverError() == QAbstractSocket.SocketError.AddressInUseError:
        return None
    return server
