"""
EL Heapq Standard Library Module

Heap queue (priority queue) algorithm, backed by Python's heapq.
"""

import heapq as _heapq_module

# _interp_ref is injected by the EL module loader when available (see
# functools.py for the same pattern), needed to call an EL-native key
# function with EL's (interp, args) calling convention.
_interp_ref = None


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _el_key_func(key):
    if key is None or not _is_el_callable(key) or _interp_ref is None:
        return key

    def wrapped(item):
        try:
            return key(_interp_ref, [item])
        except TypeError:
            return key(_interp_ref, [item], {})
    return wrapped


def heappush(heap, item):
    """Push item onto heap, maintaining the heap invariant."""
    return _heapq_module.heappush(heap, item)


def heappop(heap):
    """Pop and return the smallest item from heap."""
    return _heapq_module.heappop(heap)


def heappushpop(heap, item):
    """Push item on heap, then pop and return the smallest item."""
    return _heapq_module.heappushpop(heap, item)


def heapreplace(heap, item):
    """Pop and return the smallest item, then push the new item."""
    return _heapq_module.heapreplace(heap, item)


def heapify(x):
    """Transform list x into a heap, in-place."""
    return _heapq_module.heapify(x)


def nlargest(n, iterable, key=None):
    """Return a list of the n largest elements from iterable."""
    return _heapq_module.nlargest(n, iterable, key=_el_key_func(key))


def nsmallest(n, iterable, key=None):
    """Return a list of the n smallest elements from iterable."""
    return _heapq_module.nsmallest(n, iterable, key=_el_key_func(key))


__all__ = [
    'heappush',
    'heappop',
    'heappushpop',
    'heapreplace',
    'heapify',
    'nlargest',
    'nsmallest',
]
