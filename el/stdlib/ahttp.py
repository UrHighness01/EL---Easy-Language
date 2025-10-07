"""
Async HTTP client for EL built on top of the synchronous http module via asyncio.to_thread.

This provides non-blocking semantics in async code without adding external deps.
For high-throughput or streaming needs, consider an aiohttp/httpx-backed variant later.
"""
from __future__ import annotations
from typing import Optional, Dict, Any, Union
import asyncio
from .http import http as _http, Session as _Session, Response


class AsyncSession:
    """Async wrapper around the synchronous HTTP Session."""
    def __init__(self):
        self._session = _Session()

    async def request(self, method: str, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(self._session.request, method, url, **kwargs)

    async def get(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(self._session.get, url, **kwargs)

    async def post(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(self._session.post, url, **kwargs)

    async def put(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(self._session.put, url, **kwargs)

    async def delete(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(self._session.delete, url, **kwargs)

    async def patch(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(self._session.patch, url, **kwargs)

    async def head(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(self._session.head, url, **kwargs)

    async def options(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(self._session.options, url, **kwargs)

    async def close(self) -> None:
        await asyncio.to_thread(self._session.close)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.close()
        return False


class AHTTPModule:
    """Async HTTP operations namespace for EL."""

    # Core HTTP methods using thread offloading
    async def request(self, method: str, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(_http.request, method, url, **kwargs)

    async def get(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(_http.get, url, **kwargs)

    async def post(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(_http.post, url, **kwargs)

    async def put(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(_http.put, url, **kwargs)

    async def delete(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(_http.delete, url, **kwargs)

    async def patch(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(_http.patch, url, **kwargs)

    async def head(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(_http.head, url, **kwargs)

    async def options(self, url: str, **kwargs) -> Response:
        return await asyncio.to_thread(_http.options, url, **kwargs)

    # Sessions
    def Session(self) -> AsyncSession:
        return AsyncSession()


# Singleton instance
ahttp = AHTTPModule()
