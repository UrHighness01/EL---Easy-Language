"""
EL queue Standard Library Module

Thin FFI wrapper around Python's real queue module. EL's own
threading.Thread runs any EL-callable target synchronously (see
el/stdlib/threading.py), so these are mainly useful as plain FIFO/LIFO/
priority containers rather than for real cross-thread coordination.

NOTE: el/pure_stdlib/queue.el already exists with its own bespoke,
non-Python-compatible API (create()/PriorityQueue()/Stack() with
different signatures - no Queue/LifoQueue/SimpleQueue/Empty/Full at
all) and takes precedence whenever EL_PURE_STDLIB is set, since that
overlay is always searched first. This module is only reachable when
pure-stdlib mode is off; it's kept anyway since it gives FFI-mode
programs a real Python-compatible queue.Queue, and doesn't change the
pure-stdlib module's existing (differently-shaped) behavior at all.
"""

import queue as _queue_module

Empty = _queue_module.Empty
Full = _queue_module.Full


def Queue(maxsize=0):
    return _queue_module.Queue(maxsize)


def LifoQueue(maxsize=0):
    return _queue_module.LifoQueue(maxsize)


def PriorityQueue(maxsize=0):
    return _queue_module.PriorityQueue(maxsize)


def SimpleQueue():
    return _queue_module.SimpleQueue()


__all__ = ['Queue', 'LifoQueue', 'PriorityQueue', 'SimpleQueue', 'Empty', 'Full']
