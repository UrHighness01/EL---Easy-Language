# Pure EL contextvars - minimal drop-in for contextvars.ContextVar.
#
# Real Python's Context.run() isolates every ContextVar mutation made
# during the call - once run() returns (or raises), each var reverts to
# whatever it held beforehand, so the caller never sees changes made
# inside. This module has no equivalent task-local context switching
# (no separate per-Task/per-thread storage - just one shared mutable box
# per ContextVar), but emulates run()'s isolation by snapshotting every
# known ContextVar's value before calling fn and restoring it
# afterward, which covers the common single-threaded usage pattern (get/
# set/reset with a default, and running a callback in a "fresh" context)
# correctly even though concurrent contexts aren't truly independent.

_MISSING = {}
_all_vars = []

class ContextVar:
    def __init__(name, default=_MISSING):
        self.name = name
        self._default = default
        self._value = default
        _all_vars.append(self)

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
        known = list(_all_vars)
        snapshot = [v._value for v in known]
        try:
            return fn(*args, **kwargs)
        finally:
            i = 0
            while i < len(known):
                known[i]._value = snapshot[i]
                i = i + 1

Context = _Context

__all__ = ['ContextVar', 'Token', 'copy_context', 'Context']
