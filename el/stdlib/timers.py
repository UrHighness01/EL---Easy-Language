"""
Async timers utilities for EL.

Provides sleep(), set_timeout(), set_interval() helpers built on asyncio.
"""
from __future__ import annotations
from typing import Callable, Any, Optional
import asyncio


async def sleep(seconds: float) -> None:
    """Awaitable sleep wrapper."""
    await asyncio.sleep(seconds)


def set_timeout(callback: Callable[..., Any], delay: float, *args: Any, **kwargs: Any) -> asyncio.Task:
    """Schedule a one-shot callback after a delay. Returns the Task; cancel to abort."""
    async def _runner():
        await asyncio.sleep(delay)
        callback(*args, **kwargs)
    return asyncio.create_task(_runner())


def set_interval(callback: Callable[..., Any], interval: float, *args: Any, **kwargs: Any) -> asyncio.Task:
    """Schedule a repeated callback every interval seconds. Returns a Task; cancel to stop."""
    async def _runner():
        try:
            while True:
                await asyncio.sleep(interval)
                callback(*args, **kwargs)
        except asyncio.CancelledError:
            return
    return asyncio.create_task(_runner())


def clear_timer(task: asyncio.Task) -> None:
    """Cancel a scheduled timeout/interval task."""
    task.cancel()
