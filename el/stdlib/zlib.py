"""
EL zlib Standard Library Module

Thin FFI wrapper around Python's real zlib module for DEFLATE
compression.
"""

import zlib as _zlib_module

Z_DEFAULT_COMPRESSION = _zlib_module.Z_DEFAULT_COMPRESSION
Z_BEST_COMPRESSION = _zlib_module.Z_BEST_COMPRESSION
Z_BEST_SPEED = _zlib_module.Z_BEST_SPEED
Z_NO_COMPRESSION = _zlib_module.Z_NO_COMPRESSION


def compress(data, level=-1):
    return _zlib_module.compress(data, level)


def decompress(data, wbits=15, bufsize=16384):
    return _zlib_module.decompress(data, wbits, bufsize)


def crc32(data, value=0):
    return _zlib_module.crc32(data, value)


def adler32(data, value=1):
    return _zlib_module.adler32(data, value)


__all__ = [
    'compress', 'decompress', 'crc32', 'adler32',
    'Z_DEFAULT_COMPRESSION', 'Z_BEST_COMPRESSION', 'Z_BEST_SPEED', 'Z_NO_COMPRESSION',
]
