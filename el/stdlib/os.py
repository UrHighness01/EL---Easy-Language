from __future__ import annotations
"""
EL OS Standard Library Module

Provides operating system interface functions for file and directory operations.
"""

# Import Python's os module
import os as _os_module


class _OsTuple(tuple):
    """A plain-tuple subclass used only to make splitext()/pipe() keep
    their real tuple type through the FFI boundary.

    python_to_el()'s generic rule flattens an ordinary `tuple` into an
    EL list (losing type()/isinstance(x, tuple) and printing as
    "[...]" instead of "(...)"), but treats any tuple *subclass* as a
    PythonObject wrapper that delegates straight back to the real
    tuple's own repr/indexing/unpacking - exactly what real Python's
    os.splitext()/os.pipe() need, since they return genuine 2-tuples.
    Mirrors el/stdlib/os/path.py's _PathTuple.
    """
    __slots__ = ()


# Masquerade as the real `tuple` type itself (name/qualname/module), so
# type(os.splitext(...)) reports exactly what real Python does
# ("<class 'tuple'>"), not this internal subclass's own name.
_OsTuple.__name__ = 'tuple'
_OsTuple.__qualname__ = 'tuple'
_OsTuple.__module__ = 'builtins'


# File and directory operations
def listdir(path: str = '.') -> list:
    """
    Return a list of files and directories in the specified path.

    Args:
        path: Directory path (default: current directory)

    Returns:
        List of filenames and directory names
    """
    return _os_module.listdir(path)


def getcwd() -> str:
    """
    Return the current working directory.

    Returns:
        Absolute path to current directory
    """
    return _os_module.getcwd()


def chdir(path: str) -> None:
    """
    Change the current working directory.

    Args:
        path: Path to new working directory
    """
    _os_module.chdir(path)


def makedirs(path: str, exist_ok: bool = False) -> None:
    """
    Create a directory recursively (create parent directories as needed).

    Args:
        path: Directory path to create
        exist_ok: If True, don't raise error if directory exists
    """
    _os_module.makedirs(path, exist_ok=exist_ok)


def mkdir(path: str) -> None:
    """
    Create a single directory.

    Args:
        path: Directory path to create
    """
    _os_module.mkdir(path)


def remove(path: str) -> None:
    """
    Remove (delete) a file.

    Args:
        path: Path to file to remove
    """
    _os_module.remove(path)


def unlink(path: str) -> None:
    """
    Remove (delete) a file - same as remove() (Python's POSIX-style alias).

    Args:
        path: Path to file to remove
    """
    _os_module.unlink(path)


def replace(src: str, dst: str) -> None:
    """
    Rename src to dst, replacing dst if it exists.

    Args:
        src: Source path
        dst: Destination path
    """
    _os_module.replace(src, dst)


def rmdir(path: str) -> None:
    """
    Remove (delete) an empty directory.

    Args:
        path: Path to directory to remove
    """
    _os_module.rmdir(path)


def rename(src: str, dst: str) -> None:
    """
    Rename a file or directory.

    Args:
        src: Source path
        dst: Destination path
    """
    _os_module.rename(src, dst)


def exists(path: str) -> bool:
    """
    Check if a path exists.

    Args:
        path: Path to check

    Returns:
        True if path exists, False otherwise
    """
    return _os_module.path.exists(path)


def isfile(path: str) -> bool:
    """
    Check if path is a regular file.

    Args:
        path: Path to check

    Returns:
        True if path is a file, False otherwise
    """
    return _os_module.path.isfile(path)


def isdir(path: str) -> bool:
    """
    Check if path is a directory.

    Args:
        path: Path to check

    Returns:
        True if path is a directory, False otherwise
    """
    return _os_module.path.isdir(path)


def abspath(path: str) -> str:
    """
    Return absolute path.

    Args:
        path: Relative or absolute path

    Returns:
        Absolute version of the path
    """
    return _os_module.path.abspath(path)


def basename(path: str) -> str:
    """
    Return the base name of a path (filename without directory).

    Args:
        path: File path

    Returns:
        Base name (last component) of path
    """
    return _os_module.path.basename(path)


def dirname(path: str) -> str:
    """
    Return the directory name of a path.

    Args:
        path: File path

    Returns:
        Directory component of path
    """
    return _os_module.path.dirname(path)


def join(*paths: str) -> str:
    """
    Join one or more path components intelligently.

    Args:
        *paths: Path components to join

    Returns:
        Joined path string
    """
    return _os_module.path.join(*paths)


def walk(top: str, topdown: bool = True):
    """
    Generate the file names in a directory tree, top-down or bottom-up.

    Args:
        top: Root directory to walk
        topdown: If True, yield the root before its subdirectories

    Yields:
        (dirpath, dirnames, filenames) tuples
    """
    for dirpath, dirnames, filenames in _os_module.walk(top, topdown=topdown):
        yield (dirpath, dirnames, filenames)


def scandir(path: str = '.'):
    """
    Return an iterator of os.DirEntry objects for the given directory.

    Args:
        path: Directory path (default: current directory)
    """
    return list(_os_module.scandir(path))


def stat(path: str):
    """
    Get the status of a file or directory (an os.stat_result).

    Args:
        path: Path to check
    """
    return _os_module.stat(path)


def splitext(path: str) -> tuple:
    """
    Split the path into root and extension.

    Args:
        path: File path

    Returns:
        Tuple of (root, extension)
    """
    return _OsTuple(_os_module.path.splitext(path))


# Environment variables
environ = _os_module.environ


def getenv(key: str, default: str | None = None) -> str | None:
    """
    Get an environment variable.

    Args:
        key: Environment variable name
        default: Default value if not found

    Returns:
        Environment variable value or default
    """
    return _os_module.getenv(key, default)


# Path separator
sep = _os_module.sep
pathsep = _os_module.pathsep
linesep = _os_module.linesep
name = _os_module.name


def cpu_count() -> int | None:
    """Return the number of CPUs, or None if undetermined."""
    return _os_module.cpu_count()


def urandom(size: int) -> bytes:
    """Return a bytes object of size random bytes, suitable for cryptographic use."""
    return _os_module.urandom(size)


def getpid() -> int:
    """Return the current process id."""
    return _os_module.getpid()


def kill(pid: int, sig: int) -> None:
    """Send signal sig to process pid."""
    _os_module.kill(pid, sig)


def pipe():
    """Create a pipe, returning (read_fd, write_fd)."""
    return _OsTuple(_os_module.pipe())


# Module exports
__all__ = [
    # Directory operations
    'listdir', 'getcwd', 'chdir', 'makedirs', 'mkdir', 'rmdir',
    'walk', 'scandir', 'stat',
    # File operations
    'remove', 'unlink', 'rename', 'replace',
    # Path checks
    'exists', 'isfile', 'isdir',
    # Path operations
    'abspath', 'basename', 'dirname', 'join', 'splitext',
    # Environment
    'getenv', 'environ',
    # Constants
    'sep', 'pathsep', 'linesep', 'name',
    # Process/system
    'cpu_count', 'urandom', 'getpid', 'kill', 'pipe',
]
