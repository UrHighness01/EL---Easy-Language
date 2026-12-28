"""
EL sched Standard Library Module

Wraps Python's real sched.scheduler so EL callables (the `action`
passed to enter()/enterabs(), and the optional timefunc/delayfunc)
can be used directly - the raw sched module calls these with plain
Python calling convention, which an unwrapped EL Function/
PythonFunction can't satisfy on its own.
"""

import sched as _sched_module
import time as _time_module


def _unwrap_el_callable(f):
    # Interpreter._as_native_callable wraps EL callables in a plain Python
    # function before handing them to native APIs; unwrap so enter()'s
    # action/kwargs still go through EL's own invocation convention.
    original = getattr(f, '_el_original_callable', None)
    return original if original is not None else f


def _is_el_callable(f):
    f = _unwrap_el_callable(f)
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _adapt_fn(interp, f):
    """Wrap an EL-callable `f` into a plain Python callable so real sched
    code can call it with ordinary Python calling convention.

    Delegates to the interpreter's native invoke helper so keyword
    arguments passed to enter()/enterabs() are forwarded for every EL
    callable kind - previously a try/except TypeError fallback called the
    action with only positional args, silently dropping kwargs.
    """
    if f is None:
        return None
    f = _unwrap_el_callable(f)
    if _is_el_callable(f):
        def wrapped(*args, **kwargs):
            return interp._invoke_el_callable_native(
                f, list(args), dict(kwargs or {}))
        return wrapped
    return f


class _Scheduler:
    def __init__(self, interp, timefunc=None, delayfunc=None):
        self._interp = interp
        real_timefunc = _adapt_fn(interp, timefunc) if timefunc is not None else _time_module.monotonic
        real_delayfunc = _adapt_fn(interp, delayfunc) if delayfunc is not None else _time_module.sleep
        self._sched = _sched_module.scheduler(real_timefunc, real_delayfunc)

    def enterabs(self, time, priority, action, argument=(), kwargs=None):
        return self._sched.enterabs(time, priority, _adapt_fn(self._interp, action),
                                     argument, kwargs or {})

    def enter(self, delay, priority, action, argument=(), kwargs=None):
        return self._sched.enter(delay, priority, _adapt_fn(self._interp, action),
                                  argument, kwargs or {})

    def cancel(self, event):
        return self._sched.cancel(event)

    def empty(self):
        return self._sched.empty()

    def run(self, blocking=True):
        return self._sched.run(blocking)

    @property
    def queue(self):
        return self._sched.queue


def scheduler(interp, timefunc=None, delayfunc=None):
    return _Scheduler(interp, timefunc, delayfunc)


scheduler._el_raw_args = True

Event = _sched_module.Event


__all__ = [
    'scheduler',
    'Event',
]
