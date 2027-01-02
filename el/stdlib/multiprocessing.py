"""
EL multiprocessing Standard Library Module

Thin FFI wrapper around Python's real multiprocessing module.

Process/Pool's target/func callables must be picklable by the real
multiprocessing machinery to cross the process boundary - an EL
closure (Function/GeneratorFunction/etc.) can't be pickled (it closes
over an EL Env tied to this interpreter), so Process(target=<EL
callable>) and Pool.*map*(<EL callable>, ...) aren't usable with EL
functions, the same documented limitation ProcessPoolExecutor has in
el/stdlib/concurrent/futures.py. They still work normally with a
plain Python callable crossing the FFI boundary (e.g. one obtained
from another Python module), and every synchronization primitive
(Lock/Queue/Event/...) and informational function below works
unconditionally since those don't involve pickling an EL callable.
"""

import multiprocessing as _mp_module

Process = _mp_module.Process
Pool = _mp_module.Pool
Queue = _mp_module.Queue
JoinableQueue = _mp_module.JoinableQueue
SimpleQueue = _mp_module.SimpleQueue
Lock = _mp_module.Lock
RLock = _mp_module.RLock
Semaphore = _mp_module.Semaphore
BoundedSemaphore = _mp_module.BoundedSemaphore
Event = _mp_module.Event
Condition = _mp_module.Condition
Barrier = _mp_module.Barrier
Pipe = _mp_module.Pipe
Manager = _mp_module.Manager
Value = _mp_module.Value
Array = _mp_module.Array
RawValue = _mp_module.RawValue
RawArray = _mp_module.RawArray

ProcessError = _mp_module.ProcessError
BufferTooShort = _mp_module.BufferTooShort
AuthenticationError = _mp_module.AuthenticationError
TimeoutError = _mp_module.TimeoutError


def cpu_count():
    return _mp_module.cpu_count()


def active_children():
    return _mp_module.active_children()


def current_process():
    return _mp_module.current_process()


current_process._python_type = type(_mp_module.current_process())  # type: ignore[attr-defined]


def parent_process():
    return _mp_module.parent_process()


import multiprocessing.process as _mp_process_module
parent_process._python_type = _mp_process_module.BaseProcess  # type: ignore[attr-defined]


def get_context(method=None):
    return _mp_module.get_context(method)


def get_start_method(allow_none=False):
    return _mp_module.get_start_method(allow_none)


def set_start_method(method, force=False):
    return _mp_module.set_start_method(method, force=force)


def get_all_start_methods():
    return _mp_module.get_all_start_methods()


def freeze_support():
    return _mp_module.freeze_support()


__all__ = [
    'Process', 'Pool', 'Queue', 'JoinableQueue', 'SimpleQueue',
    'Lock', 'RLock', 'Semaphore', 'BoundedSemaphore', 'Event',
    'Condition', 'Barrier', 'Pipe', 'Manager', 'Value', 'Array',
    'RawValue', 'RawArray', 'ProcessError', 'BufferTooShort',
    'AuthenticationError', 'TimeoutError', 'cpu_count',
    'active_children', 'current_process', 'parent_process',
    'get_context', 'get_start_method', 'set_start_method',
    'get_all_start_methods', 'freeze_support',
]
