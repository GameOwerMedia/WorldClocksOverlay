"""One running copy per user session.

``QLocalServer`` releases the name when the process exits. A crashed process
leaves a stale socket, which ``removeServer`` clears before we listen.
"""

from __future__ import annotations

from PySide6.QtNetwork import QAbstractSocket, QLocalServer, QLocalSocket

SINGLE_INSTANCE_NAME = "WorldClockOverlay"


def claim_single_instance(name: str = SINGLE_INSTANCE_NAME) -> QLocalServer | None:
    """Return a listening server, or None when another instance is running.

    The caller must keep the returned server alive.
    """
    probe = QLocalSocket()
    probe.connectToServer(name)
    if probe.waitForConnected(200):
        probe.disconnectFromServer()
        return None
    QLocalServer.removeServer(name)
    server = QLocalServer()
    if server.listen(name):
        return server
    if server.serverError() == QAbstractSocket.SocketError.AddressInUseError:
        return None
    return server
