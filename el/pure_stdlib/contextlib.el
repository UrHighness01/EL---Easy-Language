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
        try:
            self._obj.close()
        except e:
            pass
        return false

def suppress(*exc_types):
    cm = _Suppress()
    cm._types = exc_types
    return cm

class _Suppress:
    def __enter__():
        return null

    def __exit__(exc):
        if exc == null:
            return false
        exc_name = str(exc)
        if "value" in exc:
            exc_name = str(exc["value"])
        i = 0
        while i < len(self._types):
            t = self._types[i]
            if exc_name == t:
                return true
            i = i + 1
        return false

def redirect_stdout(buf):
    cm = _RedirectStdout()
    cm._buf = buf
    return cm

class _RedirectStdout:
    def __enter__():
        return self._buf

    def __exit__(exc):
        return false

def ExitStack():
    es = _ExitStack()
    es._callbacks = []
    es._close_on_exit = []
    return es

class _ExitStack:
    def push(cb):
        self._callbacks = append(self._callbacks, cb)

    def push(cb):
        self._callbacks = append(self._callbacks, cb)

    def enter_context(cm):
        val = cm.__enter__()
        self._close_on_exit = append(self._close_on_exit, cm)
        return val

    def close():
        i = len(self._close_on_exit) - 1
        while i >= 0:
            try:
                self._close_on_exit[i].__exit__(null)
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
