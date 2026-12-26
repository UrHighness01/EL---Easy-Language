# Pure EL contextvars - minimal drop-in for contextvars.ContextVar.
#
# Known divergence from real Python: a real ContextVar's value is
# isolated per-Context (e.g. each asyncio Task gets its own copy via
# copy_context()) - EL has no equivalent task-local context switching,
# so this is just a single shared mutable box. Covers the common
# single-threaded/single-task usage (get/set/reset with a default).

_MISSING = {}

class ContextVar:
    def __init__(name, default=_MISSING):
        self.name = name
        self._default = default
        self._value = default

    def get(default=_MISSING):
        if self._value is not _MISSING:
            return self._value
        if default is not _MISSING:
            return default
        if self._default is not _MISSING:
            return self._default
        raise LookupError(self.name)

    def set(value):
        token = Token(self, self._value)
        self._value = value
        return token

    def reset(token):
        token._var._value = token._old_value

class Token:
    def __init__(var, old_value):
        self._var = var
        self._old_value = old_value

def copy_context():
    # Real Python's Context snapshot mechanism has no meaningful
    # equivalent here (see the module-level comment above) - returns a
    # plain no-op dict-like placeholder rather than raising, since
    # `ctx.run(fn)` is the common usage and can just call fn() directly.
    return _Context()

class _Context:
    def run(fn, *args, **kwargs):
        return fn(*args, **kwargs)

__all__ = ['ContextVar', 'Token', 'copy_context']
