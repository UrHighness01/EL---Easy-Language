"""
EL Threading Standard Library Module

Thin FFI wrapper around Python's real threading module. EL has no
native OS-thread primitives of its own, so true concurrency has to go
through the underlying Python runtime - this module exists to make
that usable from EL code with EL's own calling convention for
`target=` callables.
"""

import threading as _threading


def _unwrap_el_callable(f):
    # Interpreter._as_native_callable wraps EL callables in a plain Python
    # function before handing them to native APIs. When a target= kwarg is
    # passed to Thread/Timer, the interpreter applies that wrapping, so
    # unwrap it to retain EL's synchronous invocation path and kwargs
    # forwarding.
    original = getattr(f, '_el_original_callable', None)
    return original if original is not None else f


def _is_el_callable(f):
    f = _unwrap_el_callable(f)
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
    target = _unwrap_el_callable(target)
    if _is_el_callable(target) and _interp_ref is not None:
        def _runner():
            return _interp_ref._invoke_el_callable_native(
                target, list(args), dict(kwargs or {}))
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


# Tagged with the real type each constructs, matching el/stdlib/
# datetime.py's date/datetime convention - lets isinstance()/
# issubclass() see the real type through the wrapper instead of
# raising "arg 2 must be a class or tuple of classes".
Lock._python_type = _threading.Lock  # type: ignore[attr-defined]
# RLock is deliberately not tagged: real CPython's threading.RLock is
# itself a plain factory function (not a type), so even real Python's
# own isinstance(x, threading.RLock) raises the same TypeError - this
# isn't a gap to fix.
Event._python_type = _threading.Event  # type: ignore[attr-defined]
Condition._python_type = _threading.Condition  # type: ignore[attr-defined]
Semaphore._python_type = _threading.Semaphore  # type: ignore[attr-defined]
BoundedSemaphore._python_type = _threading.BoundedSemaphore  # type: ignore[attr-defined]


def local():
    return _threading.local()


def Barrier(parties, action=None, timeout=None):
    return _threading.Barrier(parties, action=action, timeout=timeout)


Barrier._python_type = _threading.Barrier  # type: ignore[attr-defined]


def get_ident():
    return _threading.get_ident()


def get_native_id():
    return _threading.get_native_id()


def main_thread():
    return _threading.main_thread()


def enumerate():
    return _threading.enumerate()


ThreadError = _threading.ThreadError


class Timer:
    """Wraps threading.Timer with the same EL-target handling as Thread:
    an EL callable target is slept for `interval` then invoked
    synchronously on start() (see Thread's docstring for why EL callables
    can't run on real concurrent OS threads); a plain Python target gets
    a genuine threading.Timer."""

    def __init__(self, interval, function, args=None, kwargs=None):
        self.interval = interval
        self.function = function
        self.args = tuple(args or ())
        self.kwargs = dict(kwargs or {})
        self._is_el_target = _is_el_callable(function) and _interp_ref is not None
        self._result = None
        if self._is_el_target:
            self._thread = None
        else:
            self._thread = _threading.Timer(interval, function, args=self.args, kwargs=self.kwargs)

    def start(self):
        if self._is_el_target:
            import time as _time
            _time.sleep(self.interval)
            self._result = _interp_ref._invoke_el_callable_native(
                _unwrap_el_callable(self.function), list(self.args), dict(self.kwargs))
            return
        self._thread.start()

    def join(self, timeout=None):
        if self._is_el_target:
            return
        self._thread.join(timeout)

    def cancel(self):
        if self._is_el_target:
            return
        self._thread.cancel()

    def is_alive(self):
        if self._is_el_target:
            return False
        return self._thread.is_alive()

    @property
    def name(self):
        if self._is_el_target:
            return "Timer"
        return self._thread.name
