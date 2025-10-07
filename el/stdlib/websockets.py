"""
Optional async WebSockets support for EL.

This module provides a tiny async client wrapper that uses the third-party
`websockets` package when it is installed. No hard dependency is added.

Usage (client):

    from el.stdlib.websockets import ws

    async def main():
        sock = await ws.connect("wss://echo.websocket.events")
        await sock.send("hello")
        msg = await sock.recv()
        await sock.close()

If the `websockets` package is not installed, calling ws.connect will raise a
clear error with installation guidance.
"""
from __future__ import annotations
from typing import Any, AsyncIterator, Optional


class WebSocketUnavailableError(RuntimeError):
    pass


try:
    # Import lazily; alias to avoid name collision with this module's name
    import websockets as _ws_lib  # type: ignore
except Exception:  # pragma: no cover - environment dependent
    _ws_lib = None  # type: ignore[assignment]


class WebSocket:
    """Light wrapper around a websockets client connection."""

    def __init__(self, conn: Any):
        self._conn = conn

    async def send(self, data: Any) -> None:
        await self._conn.send(data)

    async def recv(self) -> Any:
        return await self._conn.recv()

    async def close(self, code: int = 1000, reason: str = "") -> None:
        await self._conn.close(code=code, reason=reason)

    def __aiter__(self) -> AsyncIterator[Any]:
        return self._conn.__aiter__()


class WebSocketsModule:
    """Async WebSockets client namespace for EL (optional).

    Requires the `websockets` package to be installed to function.
    """

    def is_available(self) -> bool:
        return _ws_lib is not None

    async def connect(self, url: str, **kwargs: Any) -> WebSocket:
        if _ws_lib is None:
            raise WebSocketUnavailableError(
                "WebSockets support requires the 'websockets' package.\n"
                "Install with: pip install websockets"
            )
        # websockets.connect is an async function returning a connection
        conn = await _ws_lib.connect(url, **kwargs)  # type: ignore[attr-defined]
        return WebSocket(conn)


# Singleton instance
ws = WebSocketsModule()
