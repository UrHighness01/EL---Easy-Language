"""
EL shutil Standard Library Module

Thin FFI wrapper around Python's real shutil module for high-level
file operations.
"""

import shutil as _shutil_module

_interp_ref = None


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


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


def copytree(src, dst, ignore=None, dirs_exist_ok=False):
    _ignore = None
    if ignore is not None and _is_el_callable(ignore) and _interp_ref is not None:
        def _ignore(dirpath, names):
            return list(ignore(_interp_ref, [dirpath, names]))
    return _shutil_module.copytree(src, dst, ignore=_ignore, dirs_exist_ok=dirs_exist_ok)


def move(src, dst):
    return _shutil_module.move(src, dst)


def rmtree(path, ignore_errors=False, onerror=None):
    if onerror is not None and _is_el_callable(onerror) and _interp_ref is not None:
        def _onerror(func, p, exc_info):
            onerror(_interp_ref, [func, p, exc_info])
        return _shutil_module.rmtree(path, ignore_errors=ignore_errors, onerror=_onerror)
    return _shutil_module.rmtree(path, ignore_errors=ignore_errors)


def disk_usage(path):
    return _shutil_module.disk_usage(path)


def get_terminal_size(fallback=(80, 24)):
    return _shutil_module.get_terminal_size(fallback)


__all__ = [
    'which', 'copy', 'copy2', 'copyfile', 'copyfileobj', 'copytree', 'move',
    'rmtree', 'disk_usage', 'get_terminal_size',
]
