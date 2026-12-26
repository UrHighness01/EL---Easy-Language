"""
EL gzip Standard Library Module

Thin FFI wrapper around Python's real gzip module.
"""

import gzip as _gzip_module


def compress(data, compresslevel=9):
    return _gzip_module.compress(data, compresslevel)


def decompress(data):
    return _gzip_module.decompress(data)


def open(filename, mode="rb", compresslevel=9):
    return _gzip_module.open(filename, mode, compresslevel)


GzipFile = _gzip_module.GzipFile
BadGzipFile = _gzip_module.BadGzipFile


__all__ = ['compress', 'decompress', 'open', 'GzipFile', 'BadGzipFile']
