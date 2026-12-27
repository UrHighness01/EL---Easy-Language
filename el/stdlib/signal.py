"""
EL signal Standard Library Module

Thin FFI wrapper around Python's real signal module. signal() is
tagged _el_raw_args so the EL handler callable (invoked by the real
signal machinery with plain Python calling convention: handler(signum,
frame)) can be wrapped into an ordinary Python callable before being
registered.
"""

import signal as _signal_module


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _call_el(interp, f, args, kwargs):
    try:
        return f(interp, list(args), kwargs)
    except TypeError:
        return f(interp, list(args))


def _adapt_handler(interp, handler):
    """Wrap an EL-callable `handler` into a plain Python callable so
    the real signal module can invoke it with (signum, frame)."""
    if handler is None or isinstance(handler, int):
        return handler
    from el.ffi import PythonFunction, PythonMethod
    if isinstance(handler, (PythonFunction, PythonMethod)):
        return handler.py_func
    if _is_el_callable(handler):
        def wrapped(signum, frame):
            return _call_el(interp, handler, (signum, frame), {})
        return wrapped
    return handler


def signal(interp, signalnum, handler):
    return _signal_module.signal(signalnum, _adapt_handler(interp, handler))


signal._el_raw_args = True


def getsignal(signalnum):
    return _signal_module.getsignal(signalnum)


def alarm(seconds):
    return _signal_module.alarm(seconds)


def pause():
    return _signal_module.pause()


def raise_signal(signalnum):
    return _signal_module.raise_signal(signalnum)


def default_int_handler(signum, frame):
    return _signal_module.default_int_handler(signum, frame)


def strsignal(signalnum):
    return _signal_module.strsignal(signalnum)


def valid_signals():
    return _signal_module.valid_signals()


Handlers = _signal_module.Handlers
ItimerError = _signal_module.ItimerError
NSIG = _signal_module.NSIG
SIG_DFL = _signal_module.SIG_DFL
SIG_IGN = _signal_module.SIG_IGN

for _name in dir(_signal_module):
    if _name.startswith('SIG') and not _name.startswith('SIG_'):
        globals()[_name] = getattr(_signal_module, _name)
    elif _name.startswith('ITIMER_'):
        globals()[_name] = getattr(_signal_module, _name)


__all__ = [
    'signal', 'getsignal', 'alarm', 'pause', 'raise_signal',
    'default_int_handler', 'strsignal', 'valid_signals',
    'Handlers', 'ItimerError', 'NSIG', 'SIG_DFL', 'SIG_IGN',
] + [n for n in dir(_signal_module) if n.startswith('SIG') and not n.startswith('SIG_')] \
  + [n for n in dir(_signal_module) if n.startswith('ITIMER_')]
