"""
EL Heapq Standard Library Module

Heap queue (priority queue) algorithm, backed by Python's heapq.
"""

import heapq as _heapq_module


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


def nlargest(n, iterable):
    """Return a list of the n largest elements from iterable."""
    return _heapq_module.nlargest(n, iterable)


def nsmallest(n, iterable):
    """Return a list of the n smallest elements from iterable."""
    return _heapq_module.nsmallest(n, iterable)


__all__ = [
    'heappush',
    'heappop',
    'heappushpop',
    'heapreplace',
    'heapify',
    'nlargest',
    'nsmallest',
]
