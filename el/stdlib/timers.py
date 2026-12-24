"""
Async timers utilities for EL.

Provides sleep(), set_timeout(), set_interval() helpers built on asyncio.
"""
from __future__ import annotations
from typing import Callable, Any, Optional
import asyncio

# Injected by the EL module loader when available (see functools.py for
# the same pattern), needed to call an EL-native callback with EL's
# (interp, args) calling convention rather than plain_fn(*args).
_interp_ref = None


def _is_el_callable(f: Any) -> bool:
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _call_callback(callback: Callable[..., Any], args: tuple, kwargs: dict) -> Any:
    if _is_el_callable(callback) and _interp_ref is not None:
        if kwargs:
            callback._pending_kw_values = dict(kwargs)
        try:
            return callback(_interp_ref, list(args))
        except TypeError:
            return callback(_interp_ref, list(args), dict(kwargs))
    return callback(*args, **kwargs)


async def sleep(seconds: float) -> None:
    """Awaitable sleep wrapper."""
    await asyncio.sleep(seconds)


def set_timeout(callback: Callable[..., Any], delay: float, *args: Any, **kwargs: Any) -> asyncio.Task:
    """Schedule a one-shot callback after a delay. Returns the Task; cancel to abort."""
    async def _runner():
        await asyncio.sleep(delay)
        _call_callback(callback, args, kwargs)
    return asyncio.create_task(_runner())


def set_interval(callback: Callable[..., Any], interval: float, *args: Any, **kwargs: Any) -> asyncio.Task:
    """Schedule a repeated callback every interval seconds. Returns a Task; cancel to stop."""
    async def _runner():
        try:
            while True:
                await asyncio.sleep(interval)
                _call_callback(callback, args, kwargs)
        except asyncio.CancelledError:
            return
    return asyncio.create_task(_runner())


def clear_timer(task: asyncio.Task) -> None:
    """Cancel a scheduled timeout/interval task."""
    task.cancel()
