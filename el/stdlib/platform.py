"""
EL platform Standard Library Module

Thin FFI wrapper around Python's real platform module.
"""

import platform as _platform_module


def system():
    return _platform_module.system()


def release():
    return _platform_module.release()


def version():
    return _platform_module.version()


def machine():
    return _platform_module.machine()


def processor():
    return _platform_module.processor()


def python_version():
    return _platform_module.python_version()


def platform(aliased=False, terse=False):
    return _platform_module.platform(aliased, terse)


def node():
    return _platform_module.node()


def uname():
    return _platform_module.uname()


__all__ = [
    'system', 'release', 'version', 'machine', 'processor',
    'python_version', 'platform', 'node', 'uname',
]
