"""
EL Sys Standard Library Module

Provides system-specific parameters and functions.
"""

# Import Python's sys module
import sys as _sys_module


# Command-line arguments
argv = _sys_module.argv


# Platform information
platform = _sys_module.platform


# Version information
version = _sys_module.version
version_info = _sys_module.version_info


# Path information
path = _sys_module.path


# Largest value supported by the platform's Py_ssize_t type
maxsize = _sys_module.maxsize

# Byte order of the host platform ('little' or 'big')
byteorder = _sys_module.byteorder


def exit(code: int = 0) -> None:
    """
    Exit the program with the given exit code.

    Args:
        code: Exit code (0 for success, non-zero for error)
    """
    _sys_module.exit(code)


def getrecursionlimit() -> int:
    """
    Return the current value of the recursion limit.

    Returns:
        Current recursion limit
    """
    return _sys_module.getrecursionlimit()


def setrecursionlimit(limit: int) -> None:
    """
    Set the maximum depth of the Python interpreter stack.

    Args:
        limit: New recursion limit
    """
    _sys_module.setrecursionlimit(limit)


# Standard streams
stdin = _sys_module.stdin
stdout = _sys_module.stdout
stderr = _sys_module.stderr


# Module exports
__all__ = [
    # Variables
    'argv', 'platform', 'version', 'version_info', 'path', 'maxsize', 'byteorder',
    # Functions
    'exit', 'getrecursionlimit', 'setrecursionlimit',
    # Streams
    'stdin', 'stdout', 'stderr',
]
