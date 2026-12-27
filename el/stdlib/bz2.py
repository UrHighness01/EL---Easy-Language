"""
EL bz2 Standard Library Module

Thin FFI wrapper around Python's real bz2 module for BZ2 compression.
"""

import bz2 as _bz2_module


def compress(data, compresslevel=9):
    return _bz2_module.compress(data, compresslevel)


def decompress(data):
    return _bz2_module.decompress(data)


def open(filename, mode='rb', compresslevel=9, encoding=None, errors=None, newline=None):
    return _bz2_module.open(filename, mode, compresslevel=compresslevel,
                             encoding=encoding, errors=errors, newline=newline)


BZ2File = _bz2_module.BZ2File
BZ2Compressor = _bz2_module.BZ2Compressor
BZ2Decompressor = _bz2_module.BZ2Decompressor


__all__ = [
    'compress',
    'decompress',
    'open',
    'BZ2File',
    'BZ2Compressor',
    'BZ2Decompressor',
]
