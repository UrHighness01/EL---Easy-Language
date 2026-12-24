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


def dumps(obj: Any, indent: int | None = None, sort_keys: bool = False,
          separators=None, ensure_ascii: bool = True, default=None) -> str:
    """
    Serialize Python object to JSON string.

    Args:
        obj: Object to serialize (dict, list, str, int, float, bool, None)
        indent: Number of spaces for indentation (None for compact output)
        sort_keys: Sort dict keys alphabetically in the output
        separators: (item_separator, key_separator) tuple
        ensure_ascii: Escape non-ASCII characters if True
        default: Called for objects that aren't otherwise serializable

    Returns:
        JSON string representation

    Example:
        data = {"name": "Alice", "age": 30, "active": True}
        json_str = json.dumps(data, indent=2)
    """
    kwargs: dict[str, Any] = {}
    if separators is not None:
        kwargs['separators'] = tuple(separators)
    if default is not None:
        kwargs['default'] = _wrap_default(default)
    return _json_module.dumps(obj, indent=indent, sort_keys=sort_keys,
                               ensure_ascii=ensure_ascii, **kwargs)


def loads(s: str) -> Any:
    """
    Deserialize JSON string to Python object.

    Args:
        s: JSON string to parse

    Returns:
        Python object (dict, list, str, int, float, bool, None)

    Raises:
        JSONDecodeError: If string is not valid JSON

    Example:
        json_str = '{"name": "Bob", "score": 95}'
        data = json.loads(json_str)
        print(data["name"])  # "Bob"
    """
    return _json_module.loads(s)


def dump(obj: Any, file, indent: int | None = None) -> None:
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
    _json_module.dump(obj, file, indent=indent)


def load(file) -> Any:
    """
    Deserialize JSON from file to Python object.

    Args:
        file: File object (must have .read() method)

    Returns:
        Python object

    Example:
        with open("data.json", "r") as f:
            data = json.load(f)
    """
    return _json_module.load(file)


# Export JSONDecodeError for exception handling
JSONDecodeError = _json_module.JSONDecodeError


# Module exports
__all__ = [
    'dumps',
    'loads',
    'dump',
    'load',
    'JSONDecodeError',
]
