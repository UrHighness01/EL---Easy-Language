# Pure EL warnings - simplified stand-in for Python's warnings module.
# Supports the common cases: warn()/simplefilter()/filterwarnings()
# print to stderr (or are suppressed/raised per the active filter),
# and catch_warnings(record=True) collects them into a list instead.

import sys

class UserWarning:
    pass

class DeprecationWarning:
    pass

class RuntimeWarning:
    pass

class FutureWarning:
    pass

class SyntaxWarning:
    pass

class _WarningMessage:
    def __init__(message, category):
        self.message = message
        self.category = category

# "always" by default - every warning prints/records, none are
# deduplicated or filtered out, which covers the common usage pattern
# without implementing the full default/once/error/ignore/module
# filter-matching machinery.
_filter_action = "always"
_recording = null

def _category_name(category):
    if type(category) == "str":
        return category
    return getattr(category, "__name__", "UserWarning")

def warn(message, category=null, stacklevel=1):
    cat = category if category is not null else UserWarning
    if _filter_action == "ignore":
        return
    if _filter_action == "error":
        raise cat(message) if type(cat).__name__ == "Function" else RuntimeError(str(message))
    if _recording is not null:
        _recording.append(_WarningMessage(message, cat))
    else:
        text = _category_name(cat) + ": " + str(message) + "\n"
        target = __current_stderr_redirect__()
        if target is not null:
            target.write(text)
        else:
            sys.stderr.write(text)

def simplefilter(action, category=null, lineno=0, append=false):
    global _filter_action
    _filter_action = action

def filterwarnings(action, message="", category=null, module="", lineno=0, append=false):
    global _filter_action
    _filter_action = action

def resetwarnings():
    global _filter_action
    _filter_action = "always"

class catch_warnings:
    def __init__(record=false):
        self._record = record
        self._prev_filter = null
        self._prev_recording = null
        self._list = null

    def __enter__():
        global _filter_action, _recording
        self._prev_filter = _filter_action
        self._prev_recording = _recording
        if self._record:
            self._list = []
            _recording = self._list
            return self._list
        return null

    def __exit__(exc_type, exc_val, exc_tb):
        global _filter_action, _recording
        _filter_action = self._prev_filter
        # Restore whatever recording context was active before this
        # block, so a nested catch_warnings() exiting doesn't clear an
        # enclosing record=True collector.
        _recording = self._prev_recording
        return false

def deprecated(message, category=DeprecationWarning, stacklevel=1):
    # Python 3.13's warnings.deprecated class decorator - this
    # simplified version only supports the decorator-factory form
    # (`@warnings.deprecated("msg")`, always called with a message
    # argument) since that's by far the common usage; it wraps the
    # decorated function/class so every call warns once per call.
    def decorator(obj):
        if type(obj).__name__ == "ELClass":
            orig_init = obj.__init__
            def wrapped_init(*args, **kwargs):
                warn(message, category, stacklevel)
                return orig_init(*args, **kwargs)
            obj.__init__ = wrapped_init
            obj.__deprecated__ = message
            return obj

        def wrapper(*args, **kwargs):
            warn(message, category, stacklevel)
            return obj(*args, **kwargs)
        wrapper.__deprecated__ = message
        wrapper.__name__ = getattr(obj, "__name__", "wrapper")
        return wrapper
    return decorator

__all__ = [
    'warn', 'simplefilter', 'filterwarnings', 'resetwarnings', 'catch_warnings',
    'UserWarning', 'DeprecationWarning', 'RuntimeWarning', 'FutureWarning', 'SyntaxWarning',
    'deprecated',
]
