"""
EL os.path Standard Library Module

Provides Python-compatible path manipulation as its own submodule
(os.path.join(...), not just the flattened os.join(...) the top-level
os module already exposes), matching Python's real `os.path`.
"""

import os.path as _path_module


class _PathTuple(tuple):
    """A plain-tuple subclass used only to make split()/splitext()/
    splitdrive() keep their real tuple type through the FFI boundary.

    python_to_el()'s generic rule flattens an ordinary `tuple` into an
    EL list (losing type()/isinstance(x, tuple) and printing as
    "[...]" instead of "(...)"), but treats any tuple *subclass*
    (namedtuples, os.stat_result, etc.) as a PythonObject wrapper that
    delegates straight back to the real tuple's own repr/indexing/
    unpacking - exactly what real Python's os.path.split()/splitext()/
    splitdrive() need, since they return a genuine 2-tuple.
    """
    __slots__ = ()


# Masquerade as the real `tuple` type itself (name/qualname/module),
# so type(os.path.split(...)) reports exactly what real Python does
# ("<class 'tuple'>"), not this internal subclass's own name.
_PathTuple.__name__ = 'tuple'
_PathTuple.__qualname__ = 'tuple'
_PathTuple.__module__ = 'builtins'


sep = _path_module.sep
pardir = _path_module.pardir
curdir = _path_module.curdir
extsep = _path_module.extsep


def join(*paths: str) -> str:
    return _path_module.join(*paths)


def dirname(path: str) -> str:
    return _path_module.dirname(path)


def basename(path: str) -> str:
    return _path_module.basename(path)


def exists(path: str) -> bool:
    return _path_module.exists(path)


def isfile(path: str) -> bool:
    return _path_module.isfile(path)


def isdir(path: str) -> bool:
    return _path_module.isdir(path)


def isabs(path: str) -> bool:
    return _path_module.isabs(path)


def abspath(path: str) -> str:
    return _path_module.abspath(path)


def realpath(path: str) -> str:
    return _path_module.realpath(path)


def normpath(path: str) -> str:
    return _path_module.normpath(path)


def relpath(path: str, start: str = '.') -> str:
    return _path_module.relpath(path, start)


def split(path: str):
    return _PathTuple(_path_module.split(path))


def splitext(path: str):
    return _PathTuple(_path_module.splitext(path))


def expanduser(path: str) -> str:
    return _path_module.expanduser(path)


def expandvars(path: str) -> str:
    return _path_module.expandvars(path)


def normcase(path: str) -> str:
    return _path_module.normcase(path)


def islink(path: str) -> bool:
    return _path_module.islink(path)


def ismount(path: str) -> bool:
    return _path_module.ismount(path)


def getsize(path: str) -> int:
    return _path_module.getsize(path)


def getmtime(path: str) -> float:
    return _path_module.getmtime(path)


def samefile(path1: str, path2: str) -> bool:
    return _path_module.samefile(path1, path2)

def commonpath(paths) -> str:
    return _path_module.commonpath(list(paths))

def commonprefix(paths) -> str:
    return _path_module.commonprefix(list(paths))

def splitdrive(path: str):
    return _PathTuple(_path_module.splitdrive(path))


__all__ = [
    'sep', 'pardir', 'curdir', 'extsep',
    'join', 'dirname', 'basename', 'exists', 'isfile', 'isdir', 'isabs',
    'abspath', 'realpath', 'normpath', 'relpath', 'split', 'splitext',
    'expanduser', 'expandvars', 'normcase', 'islink', 'ismount',
    'getsize', 'getmtime', 'samefile',
    'commonpath', 'commonprefix', 'splitdrive',
]
