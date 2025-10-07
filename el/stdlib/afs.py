"""
Async File System Operations for EL (thread-backed)

Provides awaitable wrappers around fs.* using asyncio.to_thread.
This keeps API simple while enabling non-blocking usage from async code.
"""
from __future__ import annotations
from typing import Optional, List, Union, Any, Iterable
import asyncio
from .fs import FSModule as _FS


class AFSModule:
    """Async wrappers for file system operations.

    These functions delegate to the synchronous fs module via asyncio.to_thread,
    so they are non-blocking when used from async code. Semantics match fs.*.
    """

    # --- File I/O ---
    async def read(self, path: str, encoding: str = 'utf-8') -> str:
        return await asyncio.to_thread(_FS.read, path, encoding)

    async def write(self, path: str, content: str, encoding: str = 'utf-8') -> None:
        await asyncio.to_thread(_FS.write, path, content, encoding)

    async def append(self, path: str, content: str, encoding: str = 'utf-8') -> None:
        await asyncio.to_thread(_FS.append, path, content, encoding)

    async def read_bytes(self, path: str) -> bytes:
        return await asyncio.to_thread(_FS.read_bytes, path)

    async def write_bytes(self, path: str, data: bytes) -> None:
        await asyncio.to_thread(_FS.write_bytes, path, data)

    # --- Paths & metadata ---
    async def exists(self, path: str) -> bool:
        return await asyncio.to_thread(_FS.exists, path)

    async def is_file(self, path: str) -> bool:
        return await asyncio.to_thread(_FS.is_file, path)

    async def is_dir(self, path: str) -> bool:
        return await asyncio.to_thread(_FS.is_dir, path)

    async def size(self, path: str) -> int:
        return await asyncio.to_thread(_FS.size, path)

    async def stat(self, path: str) -> dict:
        return await asyncio.to_thread(_FS.stat, path)

    # --- Directory ops ---
    async def mkdir(self, path: str, parents: bool = False) -> None:
        # Match fs.mkdir signature (no exist_ok param)
        await asyncio.to_thread(_FS.mkdir, path, parents)

    async def rmdir(self, path: str, recursive: bool = False) -> None:
        await asyncio.to_thread(_FS.rmdir, path, recursive)

    async def listdir(self, path: str) -> List[str]:
        return await asyncio.to_thread(_FS.listdir, path)

    # --- Globbing / Walk ---
    async def glob(self, pattern: str) -> List[str]:
        return await asyncio.to_thread(_FS.glob, pattern)

    async def walk(self, path: str) -> List[dict]:
        return await asyncio.to_thread(_FS.walk, path)

    # --- File ops ---
    async def copy(self, src: str, dst: str) -> None:
        # Match fs.copy signature
        await asyncio.to_thread(_FS.copy, src, dst)

    async def move(self, src: str, dst: str) -> None:
        # Match fs.move signature
        await asyncio.to_thread(_FS.move, src, dst)

    async def remove(self, path: str) -> None:
        # Match fs.remove signature
        await asyncio.to_thread(_FS.remove, path)


# Singleton instance
afs = AFSModule()
