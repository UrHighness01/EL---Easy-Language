"""
EL Standard Library

This package contains the standard library modules for the EL language.
Each module provides functionality for common programming tasks:

- fs: File system operations (read, write, directories, etc.)
- http: HTTP client for web requests
- subprocess: Process management (planned)
- datetime: Date and time utilities (planned)
"""

from .fs import fs
from .http import http

__all__ = ['fs', 'http']
