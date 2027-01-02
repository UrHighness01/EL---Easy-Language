"""
EL Collections Standard Library Module

Provides specialized container datatypes.
"""

# Import Python's collections module
import collections as _collections_module

# Injected by the EL module loader when available (see functools.py for
# the same pattern), needed to call an EL-native default_factory with
# EL's (interp, args) calling convention instead of plain fn().
_interp_ref = None


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _wrap_factory(f):
    if f is None or not _is_el_callable(f) or _interp_ref is None:
        return f

    def wrapped(*args):
        return f(_interp_ref, list(args))
    return wrapped


def _raw_to_python(value):
    # Like el_to_python, but leaves any ELInstance found - at any
    # nesting depth, e.g. inside OrderedDict([("a", Pt(1))])'s list of
    # (key, value) tuples - alone instead of flattening it to a plain
    # dict of its fields. Needed by the constructors below
    # (Counter/deque/OrderedDict) so a custom __hash__/__eq__/__repr__
    # is still reachable once the object actually lands inside the
    # real container, rather than a lossy dict copy (which also can't
    # be hashed at all, breaking Counter outright). Only fixes
    # construction from an initial iterable - elements added
    # afterwards via a method call on the returned container (e.g. a
    # bare deque.append(...)) still go through PythonMethod's own
    # generic argument conversion, which has no equivalent raw-args
    # escape hatch yet.
    if type(value).__name__ == 'ELInstance':
        return value
    if isinstance(value, list):
        return [_raw_to_python(v) for v in value]
    if isinstance(value, tuple):
        return tuple(_raw_to_python(v) for v in value)
    if isinstance(value, dict):
        return {k: _raw_to_python(v) for k, v in value.items()}
    from el.ffi import el_to_python
    return el_to_python(value)


def Counter(interp, iterable=None, **kwds):
    """
    Dict subclass for counting hashable objects.

    Args:
        iterable: Optional iterable to count
        **kwds: Keyword arguments for initial counts

    Returns:
        Counter object

    Example:
        c = Counter(['a', 'b', 'c', 'a', 'b', 'b'])
        # Counter({'b': 3, 'a': 2, 'c': 1})
    """
    if iterable is not None:
        raw_iterable = _raw_to_python(iterable) if isinstance(iterable, (list, tuple)) else iterable
        return _collections_module.Counter(raw_iterable, **kwds)
    return _collections_module.Counter(**kwds)


Counter._el_raw_args = True
# Tagged with the real type it constructs, matching el/stdlib/
# datetime.py's date/datetime convention - lets isinstance()/
# issubclass() see the real type through this wrapper instead of
# raising "arg 2 must be a class or tuple of classes".
Counter._python_type = _collections_module.Counter  # type: ignore[attr-defined]


def defaultdict(default_factory=None, **kwargs):
    """
    Dict subclass that calls a factory function to supply missing values.

    Args:
        default_factory: Callable that returns default values
        **kwargs: Initial key-value pairs

    Returns:
        defaultdict object

    Example:
        d = defaultdict(list)
        d['key'].append(1)  # No KeyError, creates empty list first
    """
    if default_factory is not None:
        return _collections_module.defaultdict(_wrap_factory(default_factory), **kwargs)
    return _collections_module.defaultdict(**kwargs)


defaultdict._python_type = _collections_module.defaultdict  # type: ignore[attr-defined]


def OrderedDict(interp, *args, **kwds):
    """
    Dict subclass that remembers the order entries were added.

    Returns:
        OrderedDict object
    """
    raw_args = [_raw_to_python(a) for a in args]
    raw_kwds = {k: _raw_to_python(v) for k, v in kwds.items()}
    return _collections_module.OrderedDict(*raw_args, **raw_kwds)


OrderedDict._python_type = _collections_module.OrderedDict  # type: ignore[attr-defined]


OrderedDict._el_raw_args = True


def deque(interp, iterable=None, maxlen=None):
    """
    List-like container with fast appends and pops on either end.

    Args:
        iterable: Optional initial contents
        maxlen: Maximum size (older items are discarded when full)

    Returns:
        deque object

    Example:
        d = deque([1, 2, 3])
        d.append(4)      # Add to right
        d.appendleft(0)  # Add to left
    """
    if iterable is not None:
        raw_iterable = _raw_to_python(iterable) if isinstance(iterable, (list, tuple)) else iterable
        if maxlen is not None:
            return _collections_module.deque(raw_iterable, maxlen=maxlen)
        return _collections_module.deque(raw_iterable)
    if maxlen is not None:
        return _collections_module.deque(maxlen=maxlen)
    return _collections_module.deque()


deque._python_type = _collections_module.deque  # type: ignore[attr-defined]
deque._el_raw_args = True


def namedtuple(typename, field_names, **kwargs):
    """
    Factory function for creating tuple subclasses with named fields.

    Args:
        typename: Name of the new type
        field_names: Sequence of field names or space/comma separated string
        **kwargs: Additional options

    Returns:
        New tuple subclass

    Example:
        Point = namedtuple('Point', ['x', 'y'])
        p = Point(1, 2)
        print(p.x, p.y)  # 1 2
    """
    return _collections_module.namedtuple(typename, field_names, **kwargs)


def ChainMap(*maps):
    """
    Combine multiple mappings into a single view.

    Args:
        *maps: Mappings to chain

    Returns:
        ChainMap object
    """
    return _collections_module.ChainMap(*maps)


ChainMap._python_type = _collections_module.ChainMap  # type: ignore[attr-defined]


UserDict = _collections_module.UserDict
UserList = _collections_module.UserList
UserString = _collections_module.UserString


# Module exports
__all__ = [
    'Counter',
    'defaultdict',
    'OrderedDict',
    'deque',
    'namedtuple',
    'ChainMap',
    'UserDict',
    'UserList',
    'UserString',
]
