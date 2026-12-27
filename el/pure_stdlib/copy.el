# Pure EL copy - drop-in replacement for Python's copy module.
# Delegates to the __copy_dispatch builtin (defined in el/builtins.py)
# rather than going through the Python FFI, since FFI calls flatten an
# EL class instance into a bare dict (losing its class entirely) - this
# way copy()/deepcopy() work correctly on EL class instances too,
# dispatching __copy__/__deepcopy__ when defined.

def copy(x):
    return __copy_dispatch(x, false)

def deepcopy(x, memo=null):
    # memo is accepted (and threaded through to a custom __deepcopy__)
    # for Python compatibility - a __deepcopy__(memo) implementation
    # commonly recurses via copy.deepcopy(child, memo) to share one memo
    # dict across the whole recursive copy.
    return __copy_dispatch(x, true, memo)

Error = RuntimeError
error = Error

__all__ = ['copy', 'deepcopy', 'Error', 'error']
