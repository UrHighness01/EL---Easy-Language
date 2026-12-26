"""
EL Threading Standard Library Module

Thin FFI wrapper around Python's real threading module. EL has no
native OS-thread primitives of its own, so true concurrency has to go
through the underlying Python runtime - this module exists to make
that usable from EL code with EL's own calling convention for
`target=` callables.
"""

import threading as _threading


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


# Injected by the EL module loader when available, mirroring functools.py's
# _interp_ref convention, so an EL function passed as `target=` can be
# called with EL's (interp, args[, kwargs]) convention instead of a plain
# Python `target(*args, **kwargs)` call.
_interp_ref = None

def _wrap_target(target, args, kwargs):
    if target is None:
        return None
    if _is_el_callable(target) and _interp_ref is not None:
        def _runner():
            try:
                return target(_interp_ref, list(args))
            except TypeError:
                return target(_interp_ref, list(args), dict(kwargs))
        return _runner
    return lambda: target(*args, **kwargs)


class Thread:
    """Wraps threading.Thread, calling an EL `target=` with EL's own
    calling convention instead of Python's native `target(*args)`.

    The tree-walking interpreter keeps its current scope in a single
    mutable Interpreter.env attribute, shared process-wide - there is no
    way to run two EL call stacks on real, concurrently-scheduled OS
    threads without one corrupting the other's scope (e.g. a `for`
    loop's own loop variable getting clobbered mid-iteration by a
    thread's body running at the same time). So when the target is an
    EL callable, start() runs it immediately and synchronously instead
    of on a genuine OS thread - this is the only safe way to offer the
    Thread API for EL code today. Non-EL (plain Python/FFI) targets,
    which never touch self.env, still get a real OS thread.
    """

    def __init__(self, target=None, args=(), kwargs=None, name=None, daemon=None):
        kwargs = kwargs or {}
        self._is_el_target = _is_el_callable(target) and _interp_ref is not None
        self._runner = _wrap_target(target, args, kwargs)
        self._result = None
        self._ran = False
        self._name = name
        if not self._is_el_target:
            self._thread = _threading.Thread(target=self._runner, name=name, daemon=daemon)
        else:
            self._thread = None

    def start(self):
        if self._is_el_target:
            if self._runner is not None:
                self._result = self._runner()
            self._ran = True
        else:
            self._thread.start()

    def join(self, timeout=None):
        if self._is_el_target:
            return
        self._thread.join(timeout)

    def is_alive(self):
        if self._is_el_target:
            return False
        return self._thread.is_alive()

    @property
    def name(self):
        if self._is_el_target:
            return self._name
        return self._thread.name

    @property
    def daemon(self):
        if self._is_el_target:
            return False
        return self._thread.daemon


def current_thread():
    return _threading.current_thread()


def active_count():
    return _threading.active_count()


# Lock/RLock/Event/Condition/Semaphore are returned as-is: Python's real
# objects already support the context-manager protocol (__enter__/
# __exit__) and plain method calls (acquire/release/wait/set/...), both
# of which EL's with-statement and attribute-call dispatch already
# support natively for any Python object, so no wrapping is needed.
def Lock():
    return _threading.Lock()


def RLock():
    return _threading.RLock()


def Event():
    return _threading.Event()


def Condition(lock=None):
    return _threading.Condition(lock)


def Semaphore(value=1):
    return _threading.Semaphore(value)


def BoundedSemaphore(value=1):
    return _threading.BoundedSemaphore(value)


def local():
    return _threading.local()


def Barrier(parties, action=None, timeout=None):
    return _threading.Barrier(parties, action=action, timeout=timeout)
