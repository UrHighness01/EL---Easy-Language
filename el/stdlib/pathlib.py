"""
pathlib module - Object-oriented filesystem paths.

This module provides functions for working with filesystem paths.

Example:
    import pathlib

    # Create path
    p = pathlib.create_path("/tmp/example.txt")

    # Get current directory
    cwd = pathlib.cwd()

    # Check if exists
    if pathlib.exists(p):
        print("File exists!")
"""

import pathlib as _pathlib_module

# Expose Path directly so EL can do: p = pathlib.Path('/tmp'); p2 = p / 'sub'
Path = _pathlib_module.Path

def create_path(*args):
    """
    Create a Path object.

    Args:
        *args: Path components to join

    Returns:
        Path: A Path object

    Example:
        p = pathlib.create_path(".", "subdir", "file.txt")
    """
    return _pathlib_module.Path(*args)

def cwd():
    """
    Get the current working directory as a Path.

    Returns:
        Path: Current working directory

    Example:
        current = pathlib.cwd()
    """
    return _pathlib_module.Path.cwd()

def home():
    """
    Get the user's home directory as a Path.

    Returns:
        Path: Home directory

    Example:
        home_dir = pathlib.home()
    """
    return _pathlib_module.Path.home()

def exists(path):
    """
    Check if a path exists.

    Args:
        path: Path object or string

    Returns:
        bool: True if path exists

    Example:
        if pathlib.exists(p):
            print("Path exists")
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return path.exists()

def is_file(path):
    """
    Check if path is a file.

    Args:
        path: Path object or string

    Returns:
        bool: True if path is a file

    Example:
        if pathlib.is_file(p):
            print("It's a file")
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return path.is_file()

def is_dir(path):
    """
    Check if path is a directory.

    Args:
        path: Path object or string

    Returns:
        bool: True if path is a directory

    Example:
        if pathlib.is_dir(p):
            print("It's a directory")
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return path.is_dir()

def get_parent(path):
    """
    Get the parent directory of a path.

    Args:
        path: Path object or string

    Returns:
        Path: Parent directory

    Example:
        parent = pathlib.get_parent(p)
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return path.parent

def get_name(path):
    """
    Get the final component of the path.

    Args:
        path: Path object or string

    Returns:
        str: Path name

    Example:
        name = pathlib.get_name(p)
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return path.name

def get_stem(path):
    """
    Get the path name without extension.

    Args:
        path: Path object or string

    Returns:
        str: Path stem

    Example:
        stem = pathlib.get_stem(p)  # "file" from "file.txt"
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return path.stem

def get_suffix(path):
    """
    Get the file extension.

    Args:
        path: Path object or string

    Returns:
        str: File extension including dot

    Example:
        ext = pathlib.get_suffix(p)  # ".txt"
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return path.suffix

def joinpath(path, *other):
    """
    Join path components.

    Args:
        path: Base path
        *other: Additional components

    Returns:
        Path: Joined path

    Example:
        full = pathlib.joinpath(p, "subdir", "file.txt")
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return path.joinpath(*other)

def resolve(path):
    """
    Make the path absolute, resolving symlinks.

    Args:
        path: Path object or string

    Returns:
        Path: Resolved absolute path

    Example:
        abs_path = pathlib.resolve(p)
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return path.resolve()

def glob(path, pattern):
    """
    Glob the given pattern in the directory.

    Args:
        path: Directory path
        pattern: Glob pattern

    Returns:
        list: List of matching paths

    Example:
        files = pathlib.glob(p, "*.txt")
    """
    if isinstance(path, str):
        path = _pathlib_module.Path(path)
    return list(path.glob(pattern))
