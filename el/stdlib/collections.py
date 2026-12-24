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


def Counter(iterable=None, **kwds):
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
        return _collections_module.Counter(iterable, **kwds)
    return _collections_module.Counter(**kwds)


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


def OrderedDict(*args, **kwds):
    """
    Dict subclass that remembers the order entries were added.

    Returns:
        OrderedDict object
    """
    return _collections_module.OrderedDict(*args, **kwds)


def deque(iterable=None, maxlen=None):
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
        if maxlen is not None:
            return _collections_module.deque(iterable, maxlen=maxlen)
        return _collections_module.deque(iterable)
    if maxlen is not None:
        return _collections_module.deque(maxlen=maxlen)
    return _collections_module.deque()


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


# Module exports
__all__ = [
    'Counter',
    'defaultdict',
    'OrderedDict',
    'deque',
    'namedtuple',
    'ChainMap',
]
