"""
EL mimetypes Standard Library Module

Thin FFI wrapper exposing Python's real mimetypes module, for guessing
MIME types/extensions from filenames and URLs.
"""

import mimetypes as _mimetypes_module

types_map = _mimetypes_module.types_map
common_types = _mimetypes_module.common_types
encodings_map = _mimetypes_module.encodings_map
suffix_map = _mimetypes_module.suffix_map
inited = _mimetypes_module.inited


def guess_type(url, strict=True):
    return _mimetypes_module.guess_type(url, strict)


def guess_all_extensions(type, strict=True):
    return _mimetypes_module.guess_all_extensions(type, strict)


def guess_extension(type, strict=True):
    return _mimetypes_module.guess_extension(type, strict)


def add_type(type, ext, strict=True):
    return _mimetypes_module.add_type(type, ext, strict)


def init(files=None):
    return _mimetypes_module.init(files)


def read_mime_types(file):
    return _mimetypes_module.read_mime_types(file)


MimeTypes = _mimetypes_module.MimeTypes


__all__ = [
    'types_map', 'common_types', 'encodings_map', 'suffix_map', 'inited',
    'guess_type', 'guess_all_extensions', 'guess_extension', 'add_type',
    'init', 'read_mime_types', 'MimeTypes',
]
