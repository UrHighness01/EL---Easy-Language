"""
EL graphlib Standard Library Module

Thin FFI wrapper around Python's real graphlib module (topological
sorting).
"""

import graphlib as _graphlib_module

CycleError = _graphlib_module.CycleError


def TopologicalSorter(graph=None):
    return _graphlib_module.TopologicalSorter(graph)


# Tagged with the real type it constructs, matching el/stdlib/
# datetime.py's date/datetime convention - lets isinstance()/
# issubclass() see the real type through this wrapper instead of
# raising "arg 2 must be a class or tuple of classes".
TopologicalSorter._python_type = _graphlib_module.TopologicalSorter  # type: ignore[attr-defined]

__all__ = ['TopologicalSorter', 'CycleError']
