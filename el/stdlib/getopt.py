"""EL getopt Standard Library Module

Thin FFI wrapper around Python's real getopt module.
"""

import getopt as _getopt_module

GetoptError = _getopt_module.GetoptError
error = _getopt_module.error


def getopt(args, shortopts, longopts=None):
    opts, rest = _getopt_module.getopt(list(args), shortopts, longopts or [])
    return [list(pair) for pair in opts], rest


def gnu_getopt(args, shortopts, longopts=None):
    opts, rest = _getopt_module.gnu_getopt(list(args), shortopts, longopts or [])
    return [list(pair) for pair in opts], rest


__all__ = ['getopt', 'gnu_getopt', 'GetoptError', 'error']
