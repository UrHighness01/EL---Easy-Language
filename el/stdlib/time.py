"""
EL Time Standard Library Module

Provides time-related functions.
"""

# Import Python's time using importlib to avoid circular import
import time as _time_module
#REMOVED#('time')


def time() -> float:
    """
    Return the current time in seconds since the epoch (January 1, 1970, 00:00:00 UTC).

    Returns:
        Current time as a float

    Example:
        start = time.time()
        # ... do work ...
        end = time.time()
        print(f"Elapsed: {end - start} seconds")
    """
    return _time_module.time()


def sleep(seconds: float) -> None:
    """
    Suspend execution for the given number of seconds.

    Args:
        seconds: Time to sleep (can be fractional)

    Example:
        time.sleep(1.5)  # Sleep for 1.5 seconds
    """
    _time_module.sleep(seconds)


def now() -> float:
    """
    Return the current time in seconds since the epoch.
    Alias for time().

    Returns:
        Current time as a float
    """
    return _time_module.time()


def perf_counter() -> float:
    """
    Return a performance counter with the highest available resolution.
    Useful for benchmarking.

    Returns:
        Time in seconds as a float

    Example:
        start = time.perf_counter()
        # ... code to benchmark ...
        elapsed = time.perf_counter() - start
    """
    return _time_module.perf_counter()


def monotonic() -> float:
    """
    Return a monotonic clock value in seconds.
    The reference point is undefined, but values are always increasing.

    Returns:
        Time in seconds as a float
    """
    return _time_module.monotonic()


# Module exports
__all__ = [
    'time',
    'sleep',
    'now',
    'perf_counter',
    'monotonic',
]
