"""
EL Heapq Standard Library Module

Heap queue (priority queue) algorithm, backed by Python's heapq.

All functions are tagged _el_raw_args so EL values (including EL class
instances, which bridge __lt__ to Python) reach Python's heapq directly
instead of going through el_to_python's container-field conversion.
"""

import heapq as _heapq_module


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _el_key_func(key, interp):
    if key is None or not _is_el_callable(key) or interp is None:
        return key

    def wrapped(item):
        try:
            return key(interp, [item])
        except TypeError:
            return key(interp, [item], {})
    return wrapped


def _iterable(interp, obj):
    type_name = type(obj).__name__
    if type_name in ('ELInstance', 'ELClass'):
        return interp._to_iterable(obj)
    return obj


def heappush(interp, heap, item):
    """Push item onto heap, maintaining the heap invariant."""
    return _heapq_module.heappush(heap, item)

heappush._el_raw_args = True


def heappop(interp, heap):
    """Pop and return the smallest item from heap."""
    return _heapq_module.heappop(heap)

heappop._el_raw_args = True


def heappushpop(interp, heap, item):
    """Push item on heap, then pop and return the smallest item."""
    return _heapq_module.heappushpop(heap, item)

heappushpop._el_raw_args = True


def heapreplace(interp, heap, item):
    """Pop and return the smallest item, then push the new item."""
    return _heapq_module.heapreplace(heap, item)

heapreplace._el_raw_args = True


def heapify(interp, x):
    """Transform list x into a heap, in-place."""
    return _heapq_module.heapify(x)

heapify._el_raw_args = True


def nlargest(interp, n, iterable, key=None):
    """Return a list of the n largest elements from iterable."""
    return _heapq_module.nlargest(n, _iterable(interp, iterable), key=_el_key_func(key, interp))

nlargest._el_raw_args = True


def nsmallest(interp, n, iterable, key=None):
    """Return a list of the n smallest elements from iterable."""
    return _heapq_module.nsmallest(n, _iterable(interp, iterable), key=_el_key_func(key, interp))

nsmallest._el_raw_args = True


def merge(interp, *iterables, key=None, reverse=False):
    """Merge multiple sorted iterables into a single sorted iterator."""
    iterables = tuple(_iterable(interp, it) for it in iterables)
    return list(_heapq_module.merge(*iterables, key=_el_key_func(key, interp), reverse=reverse))

merge._el_raw_args = True


def heapify_max(interp, x):
    """Transform list x into a maxheap, in-place."""
    return _heapq_module.heapify_max(x)

heapify_max._el_raw_args = True


def heappush_max(interp, heap, item):
    """Push item onto maxheap, maintaining the heap invariant."""
    return _heapq_module.heappush_max(heap, item)

heappush_max._el_raw_args = True


def heappop_max(interp, heap):
    """Pop and return the largest item from maxheap."""
    return _heapq_module.heappop_max(heap)

heappop_max._el_raw_args = True


def heapreplace_max(interp, heap, item):
    """Pop and return the largest item, then push the new item (maxheap)."""
    return _heapq_module.heapreplace_max(heap, item)

heapreplace_max._el_raw_args = True


def heappushpop_max(interp, heap, item):
    """Push item on maxheap, then pop and return the largest item."""
    return _heapq_module.heappushpop_max(heap, item)

heappushpop_max._el_raw_args = True


__all__ = [
    'heappush',
    'heappop',
    'heappushpop',
    'heapreplace',
    'heapify',
    'nlargest',
    'nsmallest',
    'merge',
]

if hasattr(_heapq_module, 'heapify_max'):
    __all__ += ['heapify_max', 'heappush_max', 'heappop_max', 'heapreplace_max', 'heappushpop_max']
else:
    del heapify_max, heappush_max, heappop_max, heapreplace_max, heappushpop_max
