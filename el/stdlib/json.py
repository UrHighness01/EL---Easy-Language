from __future__ import annotations
"""
EL JSON Standard Library Module

Provides JSON encoding and decoding functionality.
"""

# Direct import of Python's json - this works because we're imported via spec_from_file_location
# which doesn't add us to sys.modules under 'json', preventing circular import
import json as _json_module

from typing import Any

# Injected by the EL module loader when available (see functools.py for
# the same pattern), needed to call an EL-native `default` callback with
# EL's (interp, args) calling convention rather than plain_fn(obj).
_interp_ref = None


def _is_el_callable(f: Any) -> bool:
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _wrap_default(default):
    if default is None or not _is_el_callable(default) or _interp_ref is None:
        return default

    def wrapped(obj):
        return default(_interp_ref, [obj])
    return wrapped


def dumps(interp, obj: Any, indent: int | None = None, sort_keys: bool = False,
          separators=None, ensure_ascii: bool = True, default=None,
          allow_nan: bool = True) -> str:
    """
    Serialize Python object to JSON string.

    Args:
        obj: Object to serialize (dict, list, str, int, float, bool, None)
        indent: Number of spaces for indentation (None for compact output)
        sort_keys: Sort dict keys alphabetically in the output
        separators: (item_separator, key_separator) tuple
        ensure_ascii: Escape non-ASCII characters if True
        default: Called for objects that aren't otherwise serializable
        allow_nan: Allow NaN/Infinity/-Infinity (non-JSON-compliant) through
            as their JavaScript-ish literals; False raises ValueError instead

    Returns:
        JSON string representation

    Example:
        data = {"name": "Alice", "age": 30, "active": True}
        json_str = json.dumps(data, indent=2)
    """
    # Tagged _el_raw_args so `obj` (and anything nested inside it) keeps
    # its real ELInstance identity instead of being flattened to a
    # plain dict of fields by the generic FFI argument conversion -
    # otherwise an ELInstance nested anywhere in `obj` always looked
    # like an already-JSON-serializable dict to the encoder, so
    # `default` was never even called on it (e.g. a custom
    # to_json()-style default callback silently never ran).
    kwargs: dict[str, Any] = {}
    if separators is not None:
        kwargs['separators'] = tuple(separators)
    if default is not None:
        global _interp_ref
        if interp is not None:
            _interp_ref = interp
        kwargs['default'] = _wrap_default(default)
    return _json_module.dumps(obj, indent=indent, sort_keys=sort_keys,
                               ensure_ascii=ensure_ascii, allow_nan=allow_nan,
                               **kwargs)


dumps._el_raw_args = True


def loads(s: str, object_hook=None, object_pairs_hook=None,
          parse_float=None, parse_int=None, parse_constant=None) -> Any:
    """
    Deserialize JSON string to Python object.

    Args:
        s: JSON string to parse
        object_hook: Called with each decoded dict, its return value used
            in its place
        object_pairs_hook: Called with the list of (key, value) pairs
            decoded for each object, its return value used in its place
            (takes priority over object_hook, matching real json.loads())
        parse_float: Called with the string of every JSON float to be
            decoded (e.g. Decimal)
        parse_int: Called with the string of every JSON int to be decoded
            (e.g. float)
        parse_constant: Called with 'NaN'/'Infinity'/'-Infinity'

    Returns:
        Python object (dict, list, str, int, float, bool, None)

    Raises:
        JSONDecodeError: If string is not valid JSON

    Example:
        json_str = '{"name": "Bob", "score": 95}'
        data = json.loads(json_str)
        print(data["name"])  # "Bob"
    """
    kwargs: dict[str, Any] = {}
    if object_hook is not None:
        kwargs['object_hook'] = _wrap_default(object_hook)
    if object_pairs_hook is not None:
        kwargs['object_pairs_hook'] = _wrap_default(object_pairs_hook)
    if parse_float is not None:
        kwargs['parse_float'] = _wrap_default(parse_float)
    if parse_int is not None:
        kwargs['parse_int'] = _wrap_default(parse_int)
    if parse_constant is not None:
        kwargs['parse_constant'] = _wrap_default(parse_constant)
    return _json_module.loads(s, **kwargs)


def _call_el_method(obj, name, args):
    """Call obj.<name>(*args) where obj may be a real Python object (a
    genuine open() file handle) or an EL-native object (e.g. io.el's
    pure-EL StringIO/BytesIO classes, which el_to_python would otherwise
    flatten to a plain dict of fields, losing their .write()/.read()
    methods entirely - so this is only reached via the _el_raw_args
    functions below, which see `obj` before that conversion happens)."""
    from el.interpreter import ELInstance
    if isinstance(obj, ELInstance):
        # Checked before the generic hasattr() branch below: ELInstance
        # exposes its EL-level methods through plain Python attribute
        # access too, but as a bound EL Function (interp, args) rather
        # than a plain Python callable - calling it the latter way is a
        # TypeError (missing the interp argument).
        if _interp_ref is None:
            raise AttributeError(f"'{obj.cls.name}' object has no attribute '{name}'")
        method = obj.get_attr(name)
        return method(_interp_ref, list(args))
    if hasattr(obj, name):
        return getattr(obj, name)(*args)
    raise AttributeError(f"'{type(obj).__name__}' object has no attribute '{name}'")


def dump(interp, obj, file, indent: int | None = None, sort_keys: bool = False,
         separators=None, default=None) -> None:
    """
    Serialize Python object to JSON and write to file.

    Args:
        obj: Object to serialize
        file: File object (must have .write() method)
        indent: Number of spaces for indentation

    Example:
        data = {"users": [{"name": "Alice"}, {"name": "Bob"}]}
        with open("data.json", "w") as f:
            json.dump(data, f, indent=2)
    """
    # `obj` must stay raw here too (see dumps()'s own docstring note) -
    # this used to flatten it via el_to_python() before ever calling
    # dumps(), re-introducing exactly the identity-loss bug dumps()
    # itself was just fixed for.
    text = dumps(interp, obj, indent=indent, sort_keys=sort_keys,
                 separators=separators, default=default)
    _call_el_method(file, 'write', [text])


dump._el_raw_args = True


def load(interp, file, object_hook=None, object_pairs_hook=None,
         parse_float=None, parse_int=None, parse_constant=None) -> Any:
    """
    Deserialize JSON from file to Python object.

    Args:
        file: File object (must have .read() method)
        (other args as in loads())

    Returns:
        Python object

    Example:
        with open("data.json", "r") as f:
            data = json.load(f)
    """
    text = _call_el_method(file, 'read', [])
    from el.ffi import el_to_python
    return loads(el_to_python(text), object_hook=object_hook,
                 object_pairs_hook=object_pairs_hook, parse_float=parse_float,
                 parse_int=parse_int, parse_constant=parse_constant)


load._el_raw_args = True


# Export JSONDecodeError for exception handling
JSONDecodeError = _json_module.JSONDecodeError

# Export JSONEncoder/JSONDecoder classes so references like
# isinstance(x, json.JSONEncoder) resolve instead of raising an
# uncatchable "attribute not found" error.
JSONEncoder = _json_module.JSONEncoder
JSONDecoder = _json_module.JSONDecoder


# Module exports
__all__ = [
    'dumps',
    'loads',
    'dump',
    'load',
    'JSONDecodeError',
    'JSONEncoder',
    'JSONDecoder',
]
