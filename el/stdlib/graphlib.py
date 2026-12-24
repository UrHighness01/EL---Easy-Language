"""
EL graphlib Standard Library Module

Thin FFI wrapper around Python's real graphlib module (topological
sorting).
"""

import graphlib as _graphlib_module

CycleError = _graphlib_module.CycleError


def TopologicalSorter(graph=None):
    return _graphlib_module.TopologicalSorter(graph)


__all__ = ['TopologicalSorter', 'CycleError']
