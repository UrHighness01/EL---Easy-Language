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


def gmtime(secs=None):
    """Convert a Unix timestamp (or now, if omitted) to a UTC struct_time."""
    return _time_module.gmtime(secs)


def localtime(secs=None):
    """Convert a Unix timestamp (or now, if omitted) to a local-time struct_time."""
    return _time_module.localtime(secs)


def mktime(t) -> float:
    """Convert a local-time struct_time back to a Unix timestamp."""
    return _time_module.mktime(t)


def strftime(format: str, t=None) -> str:
    """Format a struct_time (or now, if omitted) using strftime format codes."""
    if t is None:
        return _time_module.strftime(format)
    return _time_module.strftime(format, t)


def strptime(string: str, format: str = "%a %b %d %H:%M:%S %Y"):
    """Parse a string into a struct_time using strptime format codes."""
    return _time_module.strptime(string, format)


def time_ns() -> int:
    """Return the current time in nanoseconds since the epoch as an int."""
    return _time_module.time_ns()


def monotonic_ns() -> int:
    """Return the monotonic clock value in nanoseconds as an int."""
    return _time_module.monotonic_ns()


def perf_counter_ns() -> int:
    """Return the performance counter value in nanoseconds as an int."""
    return _time_module.perf_counter_ns()


def process_time() -> float:
    """Return the CPU time used by this process in seconds."""
    return _time_module.process_time()


def process_time_ns() -> int:
    """Return the CPU time used by this process in nanoseconds."""
    return _time_module.process_time_ns()


def thread_time() -> float:
    """Return the CPU time used by this thread in seconds."""
    return _time_module.thread_time()


def thread_time_ns() -> int:
    """Return the CPU time used by this thread in nanoseconds."""
    return _time_module.thread_time_ns()


def asctime(t=None) -> str:
    """Convert a struct_time (or now, if omitted) to an asctime() string."""
    if t is None:
        return _time_module.asctime()
    return _time_module.asctime(t)


def ctime(secs=None) -> str:
    """Convert a timestamp (or now, if omitted) to a ctime() string."""
    if secs is None:
        return _time_module.ctime()
    return _time_module.ctime(secs)


def get_clock_info(name: str):
    """Return information about the named clock."""
    return _time_module.get_clock_info(name)


def clock_gettime(clk_id):
    """Return the time of the specified clock clk_id."""
    return _time_module.clock_gettime(clk_id)


def clock_gettime_ns(clk_id):
    """Return the time of the specified clock clk_id in nanoseconds."""
    return _time_module.clock_gettime_ns(clk_id)


def clock_getres(clk_id):
    """Return the resolution of the specified clock clk_id."""
    return _time_module.clock_getres(clk_id)


def clock_settime(clk_id, time):
    """Set the time of the specified clock clk_id."""
    return _time_module.clock_settime(clk_id, time)


def clock_settime_ns(clk_id, time):
    """Set the time of the specified clock clk_id in nanoseconds."""
    return _time_module.clock_settime_ns(clk_id, time)


def tzset():
    """Reset the time conversion rules based on the TZ env var."""
    return _time_module.tzset()


# Local-timezone metadata and clock constants
altzone = _time_module.altzone
daylight = _time_module.daylight
tzname = _time_module.tzname
struct_time = _time_module.struct_time
CLOCK_REALTIME = _time_module.CLOCK_REALTIME
CLOCK_MONOTONIC = _time_module.CLOCK_MONOTONIC
CLOCK_PROCESS_CPUTIME_ID = _time_module.CLOCK_PROCESS_CPUTIME_ID
CLOCK_THREAD_CPUTIME_ID = _time_module.CLOCK_THREAD_CPUTIME_ID


# Module exports
__all__ = [
    'time',
    'sleep',
    'now',
    'perf_counter',
    'monotonic',
    'gmtime',
    'localtime',
    'mktime',
    'strftime',
    'strptime',
    'time_ns',
    'monotonic_ns',
    'perf_counter_ns',
    'process_time',
    'process_time_ns',
    'thread_time',
    'thread_time_ns',
    'asctime',
    'ctime',
    'get_clock_info', 'clock_gettime', 'clock_gettime_ns',
    'clock_getres', 'clock_settime', 'clock_settime_ns', 'tzset',
    'altzone', 'daylight', 'tzname', 'struct_time',
    'CLOCK_REALTIME', 'CLOCK_MONOTONIC',
    'CLOCK_PROCESS_CPUTIME_ID', 'CLOCK_THREAD_CPUTIME_ID',
]
