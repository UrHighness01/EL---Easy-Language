"""
datetime.py - Date and Time Operations Module

This module provides comprehensive date and time functionality for the EL language.
It wraps Python's datetime, time, and calendar modules with a clean, easy-to-use API.

Usage from EL:
    (import stdlib.datetime)
    (datetime.now)                           ; Current date/time
    (datetime.format (datetime.now) "%Y-%m-%d")  ; Format as string
    (datetime.parse "2025-01-15" "%Y-%m-%d") ; Parse from string

Author: EL Standard Library
Version: 1.0.0
"""

import datetime as dt
import time as _time
import calendar as _calendar
from typing import Optional, Union, Dict, Any
from zoneinfo import ZoneInfo, available_timezones


# ============================================================================
# Current Date/Time Functions
# ============================================================================

def now(timezone: Optional[str] = None) -> dt.datetime:
    """
    Get the current date and time.

    Args:
        timezone: Optional timezone name (e.g., 'UTC', 'America/New_York')
                 If None, uses local timezone

    Returns:
        Current datetime object

    Examples:
        >>> now()  # Local time
        datetime.datetime(2025, 10, 7, 14, 30, 0)

        >>> now('UTC')  # UTC time
        datetime.datetime(2025, 10, 7, 18, 30, 0, tzinfo=ZoneInfo('UTC'))
    """
    if timezone:
        tz = ZoneInfo(timezone)
        return dt.datetime.now(tz)
    return dt.datetime.now()


def today() -> dt.date:
    """
    Get today's date (without time component).

    Returns:
        Current date object

    Examples:
        >>> today()
        datetime.date(2025, 10, 7)
    """
    return dt.date.today()


def timestamp() -> float:
    """
    Get current Unix timestamp (seconds since epoch).

    Returns:
        Current timestamp as float

    Examples:
        >>> timestamp()
        1728318600.123456
    """
    return _time.time()


def timestamp_ms() -> int:
    """
    Get current Unix timestamp in milliseconds.

    Returns:
        Current timestamp in milliseconds

    Examples:
        >>> timestamp_ms()
        1728318600123
    """
    return int(_time.time() * 1000)


# ============================================================================
# Creation Functions
# ============================================================================

def date(year: int, month: int, day: int) -> dt.date:
    """
    Create a date object.

    Args:
        year: Year (e.g., 2025)
        month: Month (1-12)
        day: Day of month (1-31)

    Returns:
        Date object

    Examples:
        >>> date(2025, 12, 25)
        datetime.date(2025, 12, 25)
    """
    return dt.date(year, month, day)


date._python_type = dt.date  # type: ignore[attr-defined]


def datetime(year: int, month: int, day: int,
            hour: int = 0, minute: int = 0, second: int = 0,
            microsecond: int = 0, timezone: Optional[str] = None,
            tzinfo: Optional[dt.tzinfo] = None) -> dt.datetime:
    """
    Create a datetime object.

    Args:
        year: Year (e.g., 2025)
        month: Month (1-12)
        day: Day of month (1-31)
        hour: Hour (0-23, default 0)
        minute: Minute (0-59, default 0)
        second: Second (0-59, default 0)
        microsecond: Microsecond (0-999999, default 0)
        timezone: Optional timezone name

    Returns:
        Datetime object

    Examples:
        >>> datetime(2025, 12, 25, 10, 30)
        datetime.datetime(2025, 12, 25, 10, 30)

        >>> datetime(2025, 12, 25, 10, 30, timezone='UTC')
        datetime.datetime(2025, 12, 25, 10, 30, tzinfo=ZoneInfo('UTC'))
    """
    tz = tzinfo if tzinfo is not None else (ZoneInfo(timezone) if timezone else None)
    return dt.datetime(year, month, day, hour, minute, second, microsecond, tzinfo=tz)


# Tagged so attribute access on the bare `datetime` callable (e.g.
# `datetime.strptime(...)`, a classmethod in real Python) falls back
# to dt.datetime's own class attribute, the same mechanism that lets
# `str.maketrans(...)`/`bytes.fromhex(...)` work on EL's other
# builtin-type-wrapping functions.
datetime._python_type = dt.datetime  # type: ignore[attr-defined]


def from_timestamp(ts: float, timezone: Optional[str] = None) -> dt.datetime:
    """
    Create datetime from Unix timestamp.

    Args:
        ts: Unix timestamp (seconds since epoch)
        timezone: Optional timezone name

    Returns:
        Datetime object

    Examples:
        >>> from_timestamp(1728318600)
        datetime.datetime(2025, 10, 7, 14, 30, 0)

        >>> from_timestamp(1728318600, 'UTC')
        datetime.datetime(2025, 10, 7, 18, 30, 0, tzinfo=ZoneInfo('UTC'))
    """
    tz = ZoneInfo(timezone) if timezone else None
    return dt.datetime.fromtimestamp(ts, tz=tz)


# ============================================================================
# Parsing and Formatting Functions
# ============================================================================

def parse(date_string: str, format: str = "%Y-%m-%d %H:%M:%S") -> dt.datetime:
    """
    Parse a date/time string into a datetime object.

    Args:
        date_string: String to parse
        format: Format string (default: "%Y-%m-%d %H:%M:%S")

    Returns:
        Parsed datetime object

    Format codes:
        %Y - Year (4 digits)
        %m - Month (01-12)
        %d - Day (01-31)
        %H - Hour (00-23)
        %M - Minute (00-59)
        %S - Second (00-59)

    Examples:
        >>> parse("2025-12-25", "%Y-%m-%d")
        datetime.datetime(2025, 12, 25, 0, 0)

        >>> parse("12/25/2025 10:30", "%m/%d/%Y %H:%M")
        datetime.datetime(2025, 12, 25, 10, 30)
    """
    return dt.datetime.strptime(date_string, format)


def format(dt_obj: Union[dt.datetime, dt.date], format: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    Format a date/time object as a string.

    Args:
        dt_obj: Datetime or date object
        format: Format string (default: "%Y-%m-%d %H:%M:%S")

    Returns:
        Formatted string

    Examples:
        >>> format(datetime(2025, 12, 25, 10, 30), "%Y-%m-%d")
        '2025-12-25'

        >>> format(datetime(2025, 12, 25, 10, 30), "%B %d, %Y")
        'December 25, 2025'
    """
    return dt_obj.strftime(format)


def isoformat(dt_obj: Union[dt.datetime, dt.date]) -> str:
    """
    Format as ISO 8601 string.

    Args:
        dt_obj: Datetime or date object

    Returns:
        ISO 8601 formatted string

    Examples:
        >>> isoformat(datetime(2025, 12, 25, 10, 30))
        '2025-12-25T10:30:00'

        >>> isoformat(date(2025, 12, 25))
        '2025-12-25'
    """
    return dt_obj.isoformat()


# ============================================================================
# Date Arithmetic Functions
# ============================================================================

def add_days(dt_obj: Union[dt.datetime, dt.date], days: int) -> Union[dt.datetime, dt.date]:
    """
    Add days to a date/datetime.

    Args:
        dt_obj: Date or datetime object
        days: Number of days to add (can be negative)

    Returns:
        New date/datetime object

    Examples:
        >>> add_days(date(2025, 10, 7), 5)
        datetime.date(2025, 10, 12)

        >>> add_days(date(2025, 10, 7), -3)
        datetime.date(2025, 10, 4)
    """
    return dt_obj + dt.timedelta(days=days)


def add_hours(dt_obj: dt.datetime, hours: int) -> dt.datetime:
    """
    Add hours to a datetime.

    Args:
        dt_obj: Datetime object
        hours: Number of hours to add (can be negative)

    Returns:
        New datetime object

    Examples:
        >>> add_hours(datetime(2025, 10, 7, 10, 0), 5)
        datetime.datetime(2025, 10, 7, 15, 0)
    """
    return dt_obj + dt.timedelta(hours=hours)


def add_minutes(dt_obj: dt.datetime, minutes: int) -> dt.datetime:
    """
    Add minutes to a datetime.

    Args:
        dt_obj: Datetime object
        minutes: Number of minutes to add (can be negative)

    Returns:
        New datetime object

    Examples:
        >>> add_minutes(datetime(2025, 10, 7, 10, 0), 30)
        datetime.datetime(2025, 10, 7, 10, 30)
    """
    return dt_obj + dt.timedelta(minutes=minutes)


def add_seconds(dt_obj: dt.datetime, seconds: int) -> dt.datetime:
    """
    Add seconds to a datetime.

    Args:
        dt_obj: Datetime object
        seconds: Number of seconds to add (can be negative)

    Returns:
        New datetime object

    Examples:
        >>> add_seconds(datetime(2025, 10, 7, 10, 0, 0), 90)
        datetime.datetime(2025, 10, 7, 10, 1, 30)
    """
    return dt_obj + dt.timedelta(seconds=seconds)


def add(dt_obj: Union[dt.datetime, dt.date],
        days: int = 0, hours: int = 0, minutes: int = 0,
        seconds: int = 0, weeks: int = 0) -> Union[dt.datetime, dt.date]:
    """
    Add time to a date/datetime (flexible version).

    Args:
        dt_obj: Date or datetime object
        days: Number of days to add
        hours: Number of hours to add
        minutes: Number of minutes to add
        seconds: Number of seconds to add
        weeks: Number of weeks to add

    Returns:
        New date/datetime object

    Examples:
        >>> add(datetime(2025, 10, 7, 10, 0), days=1, hours=2, minutes=30)
        datetime.datetime(2025, 10, 8, 12, 30)
    """
    return dt_obj + dt.timedelta(
        days=days, hours=hours, minutes=minutes,
        seconds=seconds, weeks=weeks
    )


def diff(dt1: Union[dt.datetime, dt.date],
         dt2: Union[dt.datetime, dt.date]) -> dt.timedelta:
    """
    Calculate the difference between two dates/datetimes.

    Args:
        dt1: First date/datetime
        dt2: Second date/datetime

    Returns:
        Timedelta representing the difference (dt1 - dt2)

    Examples:
        >>> diff(date(2025, 10, 10), date(2025, 10, 7))
        datetime.timedelta(days=3)

        >>> diff(datetime(2025, 10, 7, 12, 0), datetime(2025, 10, 7, 10, 0))
        datetime.timedelta(seconds=7200)
    """
    return dt1 - dt2  # type: ignore[return-value]


def diff_days(dt1: Union[dt.datetime, dt.date],
              dt2: Union[dt.datetime, dt.date]) -> int:
    """
    Calculate the difference in days between two dates.

    Args:
        dt1: First date/datetime
        dt2: Second date/datetime

    Returns:
        Number of days (dt1 - dt2)

    Examples:
        >>> diff_days(date(2025, 10, 10), date(2025, 10, 7))
        3
    """
    return (dt1 - dt2).days  # type: ignore[operator]


def diff_seconds(dt1: dt.datetime, dt2: dt.datetime) -> int:
    """
    Calculate the difference in seconds between two datetimes.

    Args:
        dt1: First datetime
        dt2: Second datetime

    Returns:
        Number of seconds (dt1 - dt2)

    Examples:
        >>> diff_seconds(datetime(2025, 10, 7, 12, 0), datetime(2025, 10, 7, 10, 0))
        7200
    """
    return int((dt1 - dt2).total_seconds())


# ============================================================================
# Comparison Functions
# ============================================================================

def is_before(dt1: Union[dt.datetime, dt.date],
              dt2: Union[dt.datetime, dt.date]) -> bool:
    """
    Check if dt1 is before dt2.

    Args:
        dt1: First date/datetime
        dt2: Second date/datetime

    Returns:
        True if dt1 < dt2

    Examples:
        >>> is_before(date(2025, 10, 7), date(2025, 10, 10))
        True
    """
    return dt1 < dt2


def is_after(dt1: Union[dt.datetime, dt.date],
             dt2: Union[dt.datetime, dt.date]) -> bool:
    """
    Check if dt1 is after dt2.

    Args:
        dt1: First date/datetime
        dt2: Second date/datetime

    Returns:
        True if dt1 > dt2

    Examples:
        >>> is_after(date(2025, 10, 10), date(2025, 10, 7))
        True
    """
    return dt1 > dt2


def is_between(dt_obj: Union[dt.datetime, dt.date],
               start: Union[dt.datetime, dt.date],
               end: Union[dt.datetime, dt.date],
               inclusive: bool = True) -> bool:
    """
    Check if a date/datetime is between two others.

    Args:
        dt_obj: Date/datetime to check
        start: Start of range
        end: End of range
        inclusive: If True, includes boundaries (default: True)

    Returns:
        True if dt_obj is in range

    Examples:
        >>> is_between(date(2025, 10, 8), date(2025, 10, 7), date(2025, 10, 10))
        True
    """
    if inclusive:
        return start <= dt_obj <= end
    return start < dt_obj < end


# ============================================================================
# Component Extraction Functions
# ============================================================================

def year(dt_obj: Union[dt.datetime, dt.date]) -> int:
    """Get the year component."""
    return dt_obj.year


def month(dt_obj: Union[dt.datetime, dt.date]) -> int:
    """Get the month component (1-12)."""
    return dt_obj.month


def day(dt_obj: Union[dt.datetime, dt.date]) -> int:
    """Get the day component (1-31)."""
    return dt_obj.day


def hour(dt_obj: dt.datetime) -> int:
    """Get the hour component (0-23)."""
    return dt_obj.hour


def minute(dt_obj: dt.datetime) -> int:
    """Get the minute component (0-59)."""
    return dt_obj.minute


def second(dt_obj: dt.datetime) -> int:
    """Get the second component (0-59)."""
    return dt_obj.second


def weekday(dt_obj: Union[dt.datetime, dt.date]) -> int:
    """
    Get the day of week (0=Monday, 6=Sunday).

    Examples:
        >>> weekday(date(2025, 10, 7))  # Tuesday
        1
    """
    return dt_obj.weekday()


def weekday_name(dt_obj: Union[dt.datetime, dt.date]) -> str:
    """
    Get the name of the weekday.

    Examples:
        >>> weekday_name(date(2025, 10, 7))
        'Tuesday'
    """
    return dt_obj.strftime("%A")


def month_name(dt_obj: Union[dt.datetime, dt.date]) -> str:
    """
    Get the name of the month.

    Examples:
        >>> month_name(date(2025, 10, 7))
        'October'
    """
    return dt_obj.strftime("%B")


# ============================================================================
# Timezone Functions
# ============================================================================

def timezones() -> list:
    """
    Get list of available timezone names.

    Returns:
        List of timezone names

    Examples:
        >>> 'UTC' in timezones()
        True
        >>> 'America/New_York' in timezones()
        True
    """
    return sorted(available_timezones())


def to_timezone(dt_obj: dt.datetime, timezone: str) -> dt.datetime:
    """
    Convert datetime to a different timezone.

    Args:
        dt_obj: Datetime object (must have timezone info)
        timezone: Target timezone name

    Returns:
        Datetime in new timezone

    Examples:
        >>> utc_time = datetime(2025, 10, 7, 12, 0, timezone='UTC')
        >>> to_timezone(utc_time, 'America/New_York')
        datetime.datetime(2025, 10, 7, 8, 0, tzinfo=ZoneInfo('America/New_York'))
    """
    tz = ZoneInfo(timezone)
    return dt_obj.astimezone(tz)


def to_utc(dt_obj: dt.datetime) -> dt.datetime:
    """
    Convert datetime to UTC.

    Args:
        dt_obj: Datetime object (must have timezone info)

    Returns:
        Datetime in UTC

    Examples:
        >>> ny_time = datetime(2025, 10, 7, 8, 0, timezone='America/New_York')
        >>> to_utc(ny_time)
        datetime.datetime(2025, 10, 7, 12, 0, tzinfo=ZoneInfo('UTC'))
    """
    return dt_obj.astimezone(ZoneInfo('UTC'))


# ============================================================================
# Calendar Functions
# ============================================================================

def is_leap_year(year: int) -> bool:
    """
    Check if a year is a leap year.

    Args:
        year: Year to check

    Returns:
        True if leap year

    Examples:
        >>> is_leap_year(2024)
        True
        >>> is_leap_year(2025)
        False
    """
    return _calendar.isleap(year)


def days_in_month(year: int, month: int) -> int:
    """
    Get the number of days in a month.

    Args:
        year: Year
        month: Month (1-12)

    Returns:
        Number of days in the month

    Examples:
        >>> days_in_month(2025, 2)  # February 2025
        28
        >>> days_in_month(2024, 2)  # February 2024 (leap year)
        29
    """
    return _calendar.monthrange(year, month)[1]


def month_calendar(year: int, month: int) -> list:
    """
    Get calendar for a month as a list of weeks.

    Args:
        year: Year
        month: Month (1-12)

    Returns:
        List of weeks, where each week is a list of day numbers (0=no day)

    Examples:
        >>> month_calendar(2025, 10)
        [[0, 0, 1, 2, 3, 4, 5],
         [6, 7, 8, 9, 10, 11, 12],
         [13, 14, 15, 16, 17, 18, 19],
         [20, 21, 22, 23, 24, 25, 26],
         [27, 28, 29, 30, 31, 0, 0]]
    """
    return _calendar.monthcalendar(year, month)


# ============================================================================
# Utility Functions
# ============================================================================

def sleep(seconds: float):
    """
    Sleep for a specified number of seconds.

    Args:
        seconds: Number of seconds to sleep (can be fractional)

    Examples:
        >>> sleep(1.5)  # Sleep for 1.5 seconds
    """
    _time.sleep(seconds)


def to_dict(dt_obj: Union[dt.datetime, dt.date]) -> Dict[str, Any]:
    """
    Convert date/datetime to dictionary.

    Args:
        dt_obj: Date or datetime object

    Returns:
        Dictionary with date/time components

    Examples:
        >>> to_dict(datetime(2025, 10, 7, 14, 30, 45))
        {'year': 2025, 'month': 10, 'day': 7, 'hour': 14, 'minute': 30, 'second': 45}
    """
    result = {
        'year': dt_obj.year,
        'month': dt_obj.month,
        'day': dt_obj.day,
    }

    if isinstance(dt_obj, dt.datetime):
        result.update({
            'hour': dt_obj.hour,
            'minute': dt_obj.minute,
            'second': dt_obj.second,
            'microsecond': dt_obj.microsecond,
        })
        if dt_obj.tzinfo:
            result['timezone'] = str(dt_obj.tzinfo)  # type: ignore[typeddict-item]

    return result


# Real timedelta class, exposed directly (as a constructor, like
# date()/datetime() already return real dt.date/dt.datetime objects) so
# EL code can do `datetime.timedelta(days=10)` and add/subtract it from
# a date/datetime via the already-supported operator dispatch.
timedelta = dt.timedelta

# Real time-of-day class (datetime.time(hour, minute, second, ...)),
# exposed the same way - distinct from both date/datetime above and
# the unrelated `time` *module* (time.time(), time.sleep(), ...).
time = dt.time

# Real fixed-offset tzinfo class (datetime.timezone(offset)), plus its
# .utc singleton - same reasoning as timedelta/time above.
timezone = dt.timezone

# tzinfo base class, calendar bounds, and the UTC singleton (datetime.UTC
# was added in Python 3.11; timezone.utc is the same object and works on
# every supported Python version).
tzinfo = dt.tzinfo
MINYEAR = dt.MINYEAR
MAXYEAR = dt.MAXYEAR
UTC = dt.timezone.utc


# Export public API
__all__ = [
    # Current date/time
    'now', 'today', 'timestamp', 'timestamp_ms',
    # Creation
    'date', 'datetime', 'timedelta', 'time', 'timezone', 'from_timestamp',
    # Parsing/formatting
    'parse', 'format', 'isoformat',
    # Arithmetic
    'add_days', 'add_hours', 'add_minutes', 'add_seconds', 'add',
    'diff', 'diff_days', 'diff_seconds',
    # Comparison
    'is_before', 'is_after', 'is_between',
    # Components
    'year', 'month', 'day', 'hour', 'minute', 'second',
    'weekday', 'weekday_name', 'month_name',
    # Timezone
    'timezones', 'to_timezone', 'to_utc', 'tzinfo', 'UTC',
    # Bounds
    'MINYEAR', 'MAXYEAR',
    # Calendar
    'is_leap_year', 'days_in_month', 'month_calendar',
    # Utility
    'sleep', 'to_dict',
]
