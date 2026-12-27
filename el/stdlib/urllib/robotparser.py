"""
EL urllib.robotparser Standard Library Submodule

Thin FFI wrapper around Python's real urllib.robotparser
(RobotFileParser), for parsing robots.txt files.
"""

import urllib.robotparser as _robotparser_module

for _name in dir(_robotparser_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_robotparser_module, _name)

__all__ = [_name for _name in dir(_robotparser_module) if not _name.startswith('_')]
