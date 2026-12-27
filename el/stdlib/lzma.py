"""
EL lzma Standard Library Module

Thin FFI wrapper around Python's real lzma module for LZMA/XZ
compression.
"""

import lzma as _lzma_module


def compress(data, format=_lzma_module.FORMAT_XZ, check=-1, preset=None, filters=None):
    return _lzma_module.compress(data, format=format, check=check, preset=preset, filters=filters)


def decompress(data, format=_lzma_module.FORMAT_AUTO, memlimit=None, filters=None):
    return _lzma_module.decompress(data, format=format, memlimit=memlimit, filters=filters)


def open(filename, mode='rb', *, format=None, check=-1, preset=None,
         filters=None, encoding=None, errors=None, newline=None):
    return _lzma_module.open(filename, mode, format=format, check=check,
                              preset=preset, filters=filters, encoding=encoding,
                              errors=errors, newline=newline)


def is_check_supported(check):
    return _lzma_module.is_check_supported(check)


LZMAFile = _lzma_module.LZMAFile
LZMACompressor = _lzma_module.LZMACompressor
LZMADecompressor = _lzma_module.LZMADecompressor
LZMAError = _lzma_module.LZMAError

FORMAT_AUTO = _lzma_module.FORMAT_AUTO
FORMAT_XZ = _lzma_module.FORMAT_XZ
FORMAT_ALONE = _lzma_module.FORMAT_ALONE
FORMAT_RAW = _lzma_module.FORMAT_RAW

CHECK_NONE = _lzma_module.CHECK_NONE
CHECK_CRC32 = _lzma_module.CHECK_CRC32
CHECK_CRC64 = _lzma_module.CHECK_CRC64
CHECK_SHA256 = _lzma_module.CHECK_SHA256
CHECK_UNKNOWN = _lzma_module.CHECK_UNKNOWN
CHECK_ID_MAX = _lzma_module.CHECK_ID_MAX

FILTER_LZMA1 = _lzma_module.FILTER_LZMA1
FILTER_LZMA2 = _lzma_module.FILTER_LZMA2
FILTER_DELTA = _lzma_module.FILTER_DELTA
FILTER_X86 = _lzma_module.FILTER_X86
FILTER_IA64 = _lzma_module.FILTER_IA64
FILTER_ARM = _lzma_module.FILTER_ARM
FILTER_ARMTHUMB = _lzma_module.FILTER_ARMTHUMB
FILTER_POWERPC = _lzma_module.FILTER_POWERPC
FILTER_SPARC = _lzma_module.FILTER_SPARC

MF_HC3 = _lzma_module.MF_HC3
MF_HC4 = _lzma_module.MF_HC4
MF_BT2 = _lzma_module.MF_BT2
MF_BT3 = _lzma_module.MF_BT3
MF_BT4 = _lzma_module.MF_BT4

MODE_FAST = _lzma_module.MODE_FAST
MODE_NORMAL = _lzma_module.MODE_NORMAL

PRESET_DEFAULT = _lzma_module.PRESET_DEFAULT
PRESET_EXTREME = _lzma_module.PRESET_EXTREME


__all__ = [
    'compress', 'decompress', 'open', 'is_check_supported',
    'LZMAFile', 'LZMACompressor', 'LZMADecompressor', 'LZMAError',
    'FORMAT_AUTO', 'FORMAT_XZ', 'FORMAT_ALONE', 'FORMAT_RAW',
    'CHECK_NONE', 'CHECK_CRC32', 'CHECK_CRC64', 'CHECK_SHA256',
    'CHECK_UNKNOWN', 'CHECK_ID_MAX',
    'FILTER_LZMA1', 'FILTER_LZMA2', 'FILTER_DELTA', 'FILTER_X86',
    'FILTER_IA64', 'FILTER_ARM', 'FILTER_ARMTHUMB', 'FILTER_POWERPC',
    'FILTER_SPARC',
    'MF_HC3', 'MF_HC4', 'MF_BT2', 'MF_BT3', 'MF_BT4',
    'MODE_FAST', 'MODE_NORMAL',
    'PRESET_DEFAULT', 'PRESET_EXTREME',
]
