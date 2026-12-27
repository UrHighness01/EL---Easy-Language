"""shlex FFI wrapper for EL — shell-like string splitting/quoting."""
import shlex as _shlex


def split(s, comments=False, posix=True):
    """Split a string using shell-like rules."""
    return _shlex.split(s, comments=comments, posix=posix)


def quote(s):
    """Return a shell-escaped version of the string."""
    return _shlex.quote(s)


def join(split_command):
    """Concatenate tokens of a list and return a string."""
    return _shlex.join(split_command)


shlex = _shlex.shlex
