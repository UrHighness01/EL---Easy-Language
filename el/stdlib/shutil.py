"""
EL shutil Standard Library Module

Thin FFI wrapper around Python's real shutil module for high-level
file operations.
"""

import shutil as _shutil_module


def which(cmd, mode=None, path=None):
    if mode is None:
        return _shutil_module.which(cmd, path=path)
    return _shutil_module.which(cmd, mode, path)


def copy(src, dst):
    return _shutil_module.copy(src, dst)


def copy2(src, dst):
    return _shutil_module.copy2(src, dst)


def copyfile(src, dst):
    return _shutil_module.copyfile(src, dst)


def copyfileobj(fsrc, fdst, length=0):
    if length:
        _shutil_module.copyfileobj(fsrc, fdst, length)
    else:
        _shutil_module.copyfileobj(fsrc, fdst)


def copytree(src, dst):
    return _shutil_module.copytree(src, dst)


def move(src, dst):
    return _shutil_module.move(src, dst)


def rmtree(path):
    return _shutil_module.rmtree(path)


def disk_usage(path):
    return _shutil_module.disk_usage(path)


def get_terminal_size(fallback=(80, 24)):
    return _shutil_module.get_terminal_size(fallback)


__all__ = [
    'which', 'copy', 'copy2', 'copyfile', 'copyfileobj', 'copytree', 'move',
    'rmtree', 'disk_usage', 'get_terminal_size',
]
