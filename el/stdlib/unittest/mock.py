"""
EL unittest.mock Standard Library Submodule

Thin FFI wrapper around Python's real unittest.mock (Mock/MagicMock/
patch/call/etc.), for code that wants the standard
`import unittest.mock` / `unittest.mock.Mock()` form. Every public
attribute is re-exported dynamically since the exact set varies
across Python 3.9-3.13.
"""

import unittest.mock as _mock_module

for _name in dir(_mock_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_mock_module, _name)

__all__ = [_name for _name in dir(_mock_module) if not _name.startswith('_')]
