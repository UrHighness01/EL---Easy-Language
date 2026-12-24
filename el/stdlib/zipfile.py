"""
EL Zipfile Standard Library Module

Thin FFI wrapper around Python's real zipfile module. ZipFile is passed
through directly - its .write()/.read()/.namelist()/.extractall()/etc.
already work through the generic FFI PythonObject/PythonMethod
wrapping, including use as a context manager in a `with` block.
"""

import zipfile as _zipfile_module

ZipFile = _zipfile_module.ZipFile
is_zipfile = _zipfile_module.is_zipfile
BadZipFile = _zipfile_module.BadZipFile
ZIP_STORED = _zipfile_module.ZIP_STORED
ZIP_DEFLATED = _zipfile_module.ZIP_DEFLATED
ZIP_BZIP2 = _zipfile_module.ZIP_BZIP2
ZIP_LZMA = _zipfile_module.ZIP_LZMA


__all__ = [
    'ZipFile',
    'is_zipfile',
    'BadZipFile',
    'ZIP_STORED',
    'ZIP_DEFLATED',
    'ZIP_BZIP2',
    'ZIP_LZMA',
]
