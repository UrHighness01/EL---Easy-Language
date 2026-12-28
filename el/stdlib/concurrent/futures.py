"""
EL concurrent.futures Standard Library Module

Thin FFI wrapper around Python's real concurrent.futures module. EL has
no native OS-thread/process primitives of its own, so true concurrency
has to go through the underlying Python runtime - this module exists to
make that usable from EL code with EL's own calling convention for
callables passed to submit()/map().
"""

import concurrent.futures as _cf


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


# Injected by the EL module loader when available, mirroring threading.py's
# _interp_ref convention, so an EL function passed to submit()/map() can be
# called with EL's (interp, args) convention instead of a plain Python call.
_interp_ref = None


def _call_el_callable(fn, args, kwargs):
    """Invoke an EL-side callable from a worker thread, forwarding
    keyword arguments using each callable kind's own EL convention:
    - PythonFunction/PythonMethod take kwargs as a third positional dict
    - BuiltinFunction reads them from _pending_kw_capture
    - EL Function-family objects read named params from _pending_kw_values
      and **kwargs from _pending_kw_capture
    Previously kwargs were dropped entirely (the wrapper called
    fn(interp, list(args))), so submit(fn, ..., reverse=true) silently
    used the default instead.
    """
    from el.ffi import PythonFunction, PythonMethod
    if isinstance(fn, (PythonFunction, PythonMethod)):
        return fn(_interp_ref, list(args), dict(kwargs))
    type_name = type(fn).__name__
    if type_name == 'BuiltinFunction':
        if kwargs:
            fn._pending_kw_capture = dict(kwargs)
        return fn(_interp_ref, list(args))
    if kwargs:
        kw = dict(kwargs)
        params = list(getattr(fn, 'params', ()) or ())
        if getattr(fn, 'kwvar', None):
            extra = {k: v for k, v in kw.items() if k not in params}
            for k in extra:
                kw.pop(k)
            if extra:
                fn._pending_kw_capture = extra
        invalid = [k for k in kw if k not in params]
        if invalid:
            raise TypeError(
                f"got an unexpected keyword argument {invalid[0]!r}")
        if kw:
            fn._pending_kw_values = kw
    return fn(_interp_ref, list(args))


def _wrap_callable(fn):
    if _is_el_callable(fn) and _interp_ref is not None:
        return lambda *a, **kw: _call_el_callable(fn, a, kw)
    return fn


class Future:
    def __init__(self, py_future):
        self._py_future = py_future

    def result(self, timeout=None):
        return self._py_future.result(timeout)

    def exception(self, timeout=None):
        return self._py_future.exception(timeout)

    def done(self):
        return self._py_future.done()

    def running(self):
        return self._py_future.running()

    def cancel(self):
        return self._py_future.cancel()

    def cancelled(self):
        return self._py_future.cancelled()

    def add_done_callback(self, fn):
        wrapped = _wrap_callable(fn)
        self._py_future.add_done_callback(lambda pf: wrapped(Future(pf)))


class _ExecutorBase:
    def __init__(self, py_executor):
        self._py_executor = py_executor

    def submit(self, fn, *args, **kwargs):
        wrapped = _wrap_callable(fn)
        return Future(self._py_executor.submit(wrapped, *args, **kwargs))

    def map(self, fn, *iterables, timeout=None, chunksize=1):
        wrapped = _wrap_callable(fn)
        return self._py_executor.map(wrapped, *iterables, timeout=timeout, chunksize=chunksize)

    def shutdown(self, wait=True, cancel_futures=False):
        self._py_executor.shutdown(wait=wait, cancel_futures=cancel_futures)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.shutdown(wait=True)
        return False


def ThreadPoolExecutor(max_workers=None, thread_name_prefix=''):
    return _ExecutorBase(_cf.ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix=thread_name_prefix))


def ProcessPoolExecutor(max_workers=None):
    return _ExecutorBase(_cf.ProcessPoolExecutor(max_workers=max_workers))


def as_completed(futures, timeout=None):
    py_futures = [f._py_future for f in futures]
    mapping = {f._py_future: f for f in futures}
    for pf in _cf.as_completed(py_futures, timeout=timeout):
        yield mapping[pf]


def wait(futures, timeout=None, return_when=_cf.ALL_COMPLETED):
    py_futures = [f._py_future for f in futures]
    mapping = {f._py_future: f for f in futures}
    done, not_done = _cf.wait(py_futures, timeout=timeout, return_when=return_when)
    return {mapping[pf] for pf in done}, {mapping[pf] for pf in not_done}


TimeoutError = _cf.TimeoutError
CancelledError = _cf.CancelledError
ALL_COMPLETED = _cf.ALL_COMPLETED
FIRST_COMPLETED = _cf.FIRST_COMPLETED
FIRST_EXCEPTION = _cf.FIRST_EXCEPTION


__all__ = [
    'Future', 'ThreadPoolExecutor', 'ProcessPoolExecutor',
    'as_completed', 'wait',
    'TimeoutError', 'CancelledError',
    'ALL_COMPLETED', 'FIRST_COMPLETED', 'FIRST_EXCEPTION',
]
