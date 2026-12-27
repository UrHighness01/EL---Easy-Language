"""
EL zoneinfo Standard Library Module

Thin FFI wrapper around Python's real zoneinfo module, for IANA
timezone database lookups (used as a tzinfo for datetime objects).
"""

import zoneinfo as _zoneinfo_module

ZoneInfo = _zoneinfo_module.ZoneInfo
ZoneInfoNotFoundError = _zoneinfo_module.ZoneInfoNotFoundError
InvalidTZPathWarning = _zoneinfo_module.InvalidTZPathWarning
TZPATH = _zoneinfo_module.TZPATH


def available_timezones():
    return _zoneinfo_module.available_timezones()


def reset_tzpath(to=None):
    if to is None:
        return _zoneinfo_module.reset_tzpath()
    return _zoneinfo_module.reset_tzpath(to)


__all__ = [
    'ZoneInfo',
    'ZoneInfoNotFoundError',
    'InvalidTZPathWarning',
    'TZPATH',
    'available_timezones',
    'reset_tzpath',
]
