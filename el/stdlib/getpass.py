"""
EL getpass Standard Library Module

Thin FFI wrapper around Python's real getpass module, for securely
prompting for a password without echoing input.
"""

import getpass as _getpass_module


def getpass(prompt="Password: ", stream=None):
    return _getpass_module.getpass(prompt, stream)


def getuser():
    return _getpass_module.getuser()


GetPassWarning = _getpass_module.GetPassWarning


__all__ = [
    'getpass',
    'getuser',
    'GetPassWarning',
]
