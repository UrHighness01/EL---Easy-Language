# Pure EL contextlib module
# Context manager utilities without Python FFI

def nullcontext(enter_result=null):
    cm = _NullContext()
    cm._result = enter_result
    return cm

class _NullContext:
    def __enter__():
        return self._result

    def __exit__(exc):
        return false

def closing(obj):
    cm = _Closing()
    cm._obj = obj
    return cm

class _Closing:
    def __enter__():
        return self._obj

    def __exit__(exc):
        # Like real Python's contextlib.closing: close() is called
        # unconditionally, but any exception it raises propagates out
        # of the with-block rather than being swallowed - previously a
        # bare `except e: pass` here silently discarded errors from
        # close(), which real Python's closing.__exit__ never catches.
        self._obj.close()
        return false

def suppress(*exc_types):
    cm = _Suppress()
    cm._types = exc_types
    return cm

class _Suppress:
    def __enter__():
        return null

    def __exit__(exc):
        if exc is null:
            return false
        i = 0
        while i < len(self._types):
            t = self._types[i]
            # Real exception types/classes match via isinstance(); a
            # plain string "pseudo-exception" (a pre-existing EL idiom
            # where `raise "SomeError"` raises the string itself) matches
            # by direct equality instead, since isinstance() doesn't
            # accept a string as its second argument.
            if isinstance(t, str):
                exc_name = str(exc)
                if isinstance(exc, dict) and "value" in exc:
                    exc_name = str(exc["value"])
                if exc_name == t:
                    return true
            elif isinstance(exc, t):
                return true
            i = i + 1
        return false

def redirect_stdout(buf):
    cm = _RedirectStdout()
    cm._buf = buf
    return cm

class _RedirectStdout:
    # Like real Python's contextlib.redirect_stdout: makes print() (with
    # no explicit file=) write into `buf` for the duration of the `with`
    # block. EL's own `import sys` gives back a plain EL dict snapshot
    # of the real sys module, not a live binding, so reassigning
    # sys.stdout from EL code (the previous version's approach) can't
    # actually affect Python's own print() - __push_stdout_redirect__/
    # __pop_stdout_redirect__ are the real bridge, maintaining a stack
    # on the interpreter that print()'s own implementation consults.
    def __enter__():
        __push_stdout_redirect__(self._buf)
        return self._buf

    def __exit__(exc):
        __pop_stdout_redirect__()
        return false

def redirect_stderr(buf):
    cm = _RedirectStderr()
    cm._buf = buf
    return cm

class _RedirectStderr:
    # Like real Python's contextlib.redirect_stderr, but narrower in
    # scope: only pure-EL code that writes to stderr via
    # warnings.warn() (which consults __current_stderr_redirect__())
    # is actually redirected, not every possible write to the real
    # sys.stderr file object - there's no equivalent of print()'s own
    # redirect-stack hook for arbitrary stderr writes.
    def __enter__():
        __push_stderr_redirect__(self._buf)
        return self._buf

    def __exit__(exc):
        __pop_stderr_redirect__()
        return false

def ExitStack():
    es = _ExitStack()
    es._callbacks = []
    es._close_on_exit = []
    return es

class _ExitStack:
    def __enter__():
        return self

    def __exit__(exc):
        self.close()
        return false

    def push(cb):
        # Like real Python's ExitStack.push(): if `cb` is a context
        # manager (has __exit__), register that __exit__ as the
        # callback (invoked with the standard (exc_type, exc, tb)
        # signature, or EL's single-exception form when it declares
        # only one param); otherwise register `cb` itself as a plain
        # callable taking those 3 args. Previously this appended `cb`
        # straight to _callbacks, so close() called `cm()` - which
        # failed (not callable) and was silently swallowed by the
        # `except e: pass`, meaning a pushed context manager's __exit__
        # never ran at all.
        if hasattr(cb, "__exit__"):
            def wrapper():
                exit_fn = cb.__exit__
                if hasattr(exit_fn, "params") and len(exit_fn.params) >= 3:
                    exit_fn(null, null, null)
                else:
                    exit_fn(null)
            self._callbacks = append(self._callbacks, wrapper)
        else:
            def wrapper():
                cb(null, null, null)
            self._callbacks = append(self._callbacks, wrapper)
        return cb

    def callback(cb, *args, **kwargs):
        # Like push(), but for a plain callback (not itself a context
        # manager's __exit__) that takes its own arguments - registers
        # a zero-arg wrapper that calls `cb(*args, **kwargs)` at close(),
        # matching Python's ExitStack.callback().
        def wrapper():
            return cb(*args, **kwargs)
        self._callbacks = append(self._callbacks, wrapper)
        return cb

    def enter_context(cm):
        val = cm.__enter__()
        self._close_on_exit = append(self._close_on_exit, cm)
        return val

    def close():
        i = len(self._close_on_exit) - 1
        while i >= 0:
            try:
                exit_fn = self._close_on_exit[i].__exit__
                # A user class's __exit__ may declare Python's usual
                # 3-param (exc_type, exc, tb) signature instead of EL's
                # single-exception-value shortcut - detect via the
                # bound method's own .params the same way the
                # with-statement itself does, so either form works
                # here too (previously only the 1-arg form was ever
                # called, and the bare `except e:` below silently
                # swallowed the resulting "Missing required argument"
                # error for any 3-param __exit__).
                if hasattr(exit_fn, "params") and len(exit_fn.params) >= 3:
                    exit_fn(null, null, null)
                else:
                    exit_fn(null)
            except e:
                pass
            i = i - 1

        i = len(self._callbacks) - 1
        while i >= 0:
            try:
                self._callbacks[i]()
            except e:
                pass
            i = i - 1
        self._callbacks = []
        self._close_on_exit = []

    def pop_all():
        result = ExitStack()
        result._callbacks = self._callbacks
        result._close_on_exit = self._close_on_exit
        self._callbacks = []
        self._close_on_exit = []
        return result

def contextmanager(genfunc):
    # Decorator turning a generator function with a single yield into a
    # context manager, like Python's @contextlib.contextmanager: code
    # before the yield runs on __enter__ (its yielded value is the `as`
    # value), code after it runs on __exit__, and a try/finally around
    # the yield lets it clean up on an exception from the with-block.
    def wrapper(*args, **kwargs):
        gen = genfunc(*args, **kwargs)
        cm = _GeneratorContextManager()
        cm._gen = gen
        return cm
    return wrapper

class _GeneratorContextManager:
    def __enter__():
        return next(self._gen)

    def __exit__(exc):
        if exc is null:
            try:
                next(self._gen)
            except StopIteration:
                return false
            raise RuntimeError("generator didn't stop")
        else:
            # Let the generator see the exception (so its try/finally can
            # clean up). If it swallows it (StopIteration) the with-
            # block's exception is suppressed; if it lets the same
            # exception propagate unchanged, falling through to `return
            # false` leaves it for the with-statement's own machinery to
            # re-raise. But if the generator's except clause raises a
            # *different* exception (e.g. converting ValueError to
            # RuntimeError), that new exception must actually replace
            # the original - letting it propagate out of this function
            # (rather than being caught and swallowed here) does exactly
            # that, matching real Python's GeneratorContextManager.
            try:
                self._gen.throw(exc)
                return false
            except StopIteration:
                return true
