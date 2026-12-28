"""
EL Asyncio Standard Library Module

Provides async/await utilities for concurrent programming.
"""

import asyncio as _asyncio
from typing import Any, List


def _is_el_callable(f):
    return type(f).__name__ in ('Function', 'AsyncFunction', 'GeneratorFunction',
                                 'BuiltinFunction', 'PythonFunction', 'PythonMethod',
                                 'ELClass')


async def gather(*awaitables, return_exceptions=False):
    """
    Run multiple awaitables concurrently and return their results.

    Usage:
        results = await asyncio.gather(coro1(), coro2(), coro3())
    """
    results = await _asyncio.gather(*awaitables, return_exceptions=return_exceptions)
    if return_exceptions:
        from el.interpreter import UserExceptionEL

        results = [
            r.value if isinstance(r, UserExceptionEL) else r for r in results
        ]
    return results


def wait(awaitables, timeout=None):
    """
    Wait for awaitables to complete with optional timeout.

    Returns: (done, pending) sets of Tasks/Futures

    Usage:
        done, pending = await asyncio.wait([coro1(), coro2()], timeout=5.0)
    """
    if timeout is not None:
        return _asyncio.wait(awaitables, timeout=timeout)
    return _asyncio.wait(awaitables)


async def sleep(seconds):
    """
    Async sleep for the specified number of seconds.

    Usage:
        await asyncio.sleep(1.0)  # Sleep for 1 second
    """
    await _asyncio.sleep(seconds)


def create_task(coro):
    """
    Create a Task from a coroutine.

    Usage:
        task = asyncio.create_task(my_coro())
        result = await task
    """
    return _asyncio.create_task(coro)


def current_task():
    """
    Return the currently running Task, or null if not called from a Task.

    Usage:
        task = asyncio.current_task()
    """
    return _asyncio.current_task()


def all_tasks():
    """
    Return the set of not-yet-finished Task objects in the current loop.

    Usage:
        tasks = asyncio.all_tasks()
    """
    return _asyncio.all_tasks()


def run(coro):
    """
    Run a coroutine to completion and return the result.
    This is the entry point for async programs.

    Usage:
        result = asyncio.run(main())
    """
    return _asyncio.run(coro)


async def wait_for(awaitable, timeout):
    """
    Wait for an awaitable with a timeout.
    Raises TimeoutError if timeout occurs.

    Usage:
        result = await asyncio.wait_for(coro(), timeout=5.0)
    """
    return await _asyncio.wait_for(awaitable, timeout)


async def shield(awaitable):
    """
    Protect an awaitable from cancellation.

    Usage:
        result = await asyncio.shield(coro())
    """
    return await _asyncio.shield(awaitable)


async def to_thread(interp, func, *args, **kwargs):
    """
    Run a synchronous function in a separate thread without blocking
    the event loop.

    Usage:
        result = await asyncio.to_thread(blocking_func, arg1, arg2)
    """
    if _is_el_callable(func):
        # Route through the interpreter's unified EL-callable helper so
        # keyword arguments work for every callable kind (EL Function
        # objects, BuiltinFunctions, classes, PythonFunction/Method
        # wrappers) instead of only PythonFunction/PythonMethod.
        call = lambda: interp._invoke_el_callable_native(func, list(args), dict(kwargs))
        return await _asyncio.to_thread(call)
    return await _asyncio.to_thread(func, *args, **kwargs)


to_thread._el_raw_args = True


def get_event_loop():
    """
    Get the current event loop.

    Usage:
        loop = asyncio.get_event_loop()
    """
    try:
        return _asyncio.get_running_loop()
    except RuntimeError:
        return _asyncio.new_event_loop()


def new_event_loop():
    """
    Create a new event loop.

    Usage:
        loop = asyncio.new_event_loop()
    """
    return _asyncio.new_event_loop()


def set_event_loop(loop):
    """
    Set the current event loop.

    Usage:
        asyncio.set_event_loop(loop)
    """
    _asyncio.set_event_loop(loop)


Queue = _asyncio.Queue
LifoQueue = _asyncio.LifoQueue
PriorityQueue = _asyncio.PriorityQueue
QueueEmpty = _asyncio.QueueEmpty
QueueFull = _asyncio.QueueFull
Lock = _asyncio.Lock
Event = _asyncio.Event
Semaphore = _asyncio.Semaphore
BoundedSemaphore = _asyncio.BoundedSemaphore
Condition = _asyncio.Condition
Barrier = getattr(_asyncio, 'Barrier', None)
# TaskGroup needs Python 3.11+ (this project's CI matrix goes back to
# 3.9) - fall back to None rather than AttributeError on import, same
# as Barrier (3.11+) above.
TaskGroup = getattr(_asyncio, 'TaskGroup', None)
# asyncio.timeout() needs Python 3.11+ (this project's CI matrix goes
# back to 3.9) - fall back to None rather than AttributeError on import,
# same pattern as Barrier/TaskGroup above.
timeout = getattr(_asyncio, 'timeout', None)


# Export TimeoutError as whatever the real asyncio module itself raises
# on this Python version. On 3.11+ asyncio.TimeoutError is unified with
# the builtin TimeoutError (an OSError subclass); on 3.10 and earlier it
# is a distinct, unrelated Exception subclass
# (asyncio.exceptions.TimeoutError) - `TimeoutError = TimeoutError` (the
# builtin) always succeeds regardless of version, since the builtin
# TimeoutError has existed since Python 3.3, so that previous
# NameError-based detection never actually picked the asyncio-specific
# class on pre-3.11 and `except asyncio.TimeoutError:` could never match
# what wait_for() actually raised there.
TimeoutError = _asyncio.TimeoutError
CancelledError = _asyncio.CancelledError


# Module exports
__all__ = [
    'gather',
    'wait',
    'sleep',
    'create_task',
    'current_task',
    'all_tasks',
    'run',
    'wait_for',
    'shield',
    'to_thread',
    'get_event_loop',
    'new_event_loop',
    'set_event_loop',
    'TimeoutError',
    'CancelledError',
    'Queue',
    'LifoQueue',
    'PriorityQueue',
    'QueueEmpty',
    'QueueFull',
    'Lock',
    'Event',
    'Semaphore',
    'BoundedSemaphore',
    'Condition',
    'Barrier',
    'TaskGroup',
    'timeout',
]
