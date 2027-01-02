"""
Foreign Function Interface (FFI) for EL Language

Enables importing and calling Python modules and functions from EL code.
Provides automatic type conversion between EL and Python objects.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
import importlib
import sys
from inspect import signature, Parameter, isclass, ismethod, isfunction


def _wrap_ffi_call_error(call_name: str, e: Exception) -> Exception:
    """Wrap an exception raised while calling into a Python function/
    method through the FFI boundary, preserving its EL-catchable type
    instead of flattening it into a generic, untagged RuntimeErrorEL -
    previously `except TypeError:`/`except ValueError:`/etc. around a
    call to an FFI-wrapped function (e.g. functools.total_ordering,
    which can itself call back into EL code that raises) could never
    catch the real exception, only ever a bare "Error calling X: ..."
    RuntimeErrorEL no matter what was actually raised."""
    from .interpreter import RuntimeErrorEL, UserExceptionEL, _wrap_native_exc
    if isinstance(e, (UserExceptionEL, RuntimeErrorEL)):
        return e
    return _wrap_native_exc(e)


class PythonModule:
    """Wrapper for imported Python modules"""

    def __init__(self, module_name: str, py_module: Any):
        self.module_name = module_name
        self.py_module = py_module
        # Cache attributes for performance
        self._attr_cache: Dict[str, Any] = {}

    def get_attr(self, name: str) -> Any:
        """Get attribute from Python module"""
        if name in self._attr_cache:
            return self._attr_cache[name]

        if not hasattr(self.py_module, name):
            raise AttributeError(f"Module '{self.module_name}' has no attribute '{name}'")

        attr = getattr(self.py_module, name)

        # Wrap classes and functions
        if isclass(attr):
            wrapped = PythonClass(name, attr, self.module_name)
        elif isfunction(attr) or ismethod(attr):
            wrapped = PythonFunction(name, attr, self.module_name)
        else:
            # Direct value (constant, etc.)
            wrapped = attr

        self._attr_cache[name] = wrapped
        return wrapped

    def __repr__(self) -> str:
        return f"<PythonModule '{self.module_name}'>"


class PythonClass:
    """Wrapper for Python classes to enable instantiation from EL"""

    def __init__(self, class_name: str, py_class: type, module_name: str = ""):
        self.class_name = class_name
        self.py_class = py_class
        self.module_name = module_name

    def __call__(self, interp: Any, args: List[Any], kwargs: dict | None = None) -> Any:
        """Instantiate Python class with EL arguments"""
        # Convert EL arguments to Python
        py_args = [el_to_python(arg) for arg in args]
        py_kwargs = {k: el_to_python(v) for k, v in (kwargs or {}).items()}

        try:
            # Create instance
            instance = self.py_class(*py_args, **py_kwargs)
            # Wrap the instance
            return PythonObject(instance, self.class_name)
        except Exception as e:
            from .interpreter import RuntimeErrorEL
            raise RuntimeErrorEL(f"Error creating {self.class_name}: {e}")

    def __repr__(self) -> str:
        return f"<PythonClass '{self.class_name}'>"


class PythonObject:
    """Wrapper for Python object instances"""

    def __init__(self, py_obj: Any, class_name: str = ""):
        self.py_obj = py_obj
        self.class_name = class_name or type(py_obj).__name__

    def get_attr(self, name: str) -> Any:
        """Get attribute/method from Python object"""
        if not hasattr(self.py_obj, name):
            raise AttributeError(f"Object '{self.class_name}' has no attribute '{name}'")

        attr = getattr(self.py_obj, name)

        # Wrap methods
        if callable(attr):
            return PythonMethod(name, attr, self)
        else:
            # Convert Python value to EL
            return python_to_el(attr)

    def set_attr(self, name: str, value: Any) -> None:
        """Set attribute on Python object"""
        py_value = el_to_python(value)
        setattr(self.py_obj, name, py_value)

    def __repr__(self) -> str:
        # Delegate to the wrapped object's own __repr__ (e.g. real
        # Python's xml.etree.ElementTree.Element reprs itself as
        # "<Element 'tag' at 0x...>") rather than this generic wrapper
        # format, which showed up whenever such an object appeared
        # inside a printed list/dict (a single wrapped value calling
        # str()/print() on it directly already went through
        # PythonObject's own __str__/other dunders and displayed
        # correctly - only this repr-inside-a-container path was wrong).
        try:
            return repr(self.py_obj)
        except Exception:
            return f"<PythonObject '{self.class_name}' at {id(self.py_obj)}>"

    def __truediv__(self, other: Any) -> Any:
        result = self.py_obj / (other.py_obj if isinstance(other, PythonObject) else other)
        return python_to_el(result)

    def __rtruediv__(self, other: Any) -> Any:
        result = (other.py_obj if isinstance(other, PythonObject) else other) / self.py_obj
        return python_to_el(result)

    def __add__(self, other: Any) -> Any:
        result = self.py_obj + (other.py_obj if isinstance(other, PythonObject) else other)
        return python_to_el(result)

    def __radd__(self, other: Any) -> Any:
        result = (other.py_obj if isinstance(other, PythonObject) else other) + self.py_obj
        return python_to_el(result)

    def __str__(self) -> str:
        return str(self.py_obj)

    def __int__(self) -> int:
        # Lets EL's int() builtin work on a wrapped Python object that
        # defines __int__/__index__ (e.g. ipaddress.IPv4Address) instead
        # of raising "int() argument must be a string, a bytes-like
        # object or a real number, not 'PythonObject'" - real Python's
        # own int()/index() protocol falls back the same way.
        if hasattr(self.py_obj, '__int__'):
            return int(self.py_obj)
        if hasattr(self.py_obj, '__index__'):
            return self.py_obj.__index__()
        raise TypeError(f"int() argument must be a string, a bytes-like object or a real number, not '{self.class_name}'")

    def __index__(self) -> int:
        if hasattr(self.py_obj, '__index__'):
            return self.py_obj.__index__()
        return self.__int__()

    def __float__(self) -> float:
        return float(self.py_obj)

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, PythonObject):
            return self.py_obj == other.py_obj
        return self.py_obj == other

    def __hash__(self) -> int:
        return hash(self.py_obj)

    def __iter__(self):
        for item in self.py_obj:
            yield python_to_el(item)

    def __next__(self):
        # Lets EL's next() builtin (which calls Python's own next())
        # work on a PythonObject wrapping a real iterator that isn't
        # itself iterable via a for-loop first (e.g. one of the two
        # objects returned by itertools.tee()) - PythonObject only
        # defined __iter__ before, so next() raised "object is not an
        # iterator" even though the wrapped object supports it fine.
        return python_to_el(next(self.py_obj))

    def __len__(self) -> int:
        return len(self.py_obj)

    def __bool__(self) -> bool:
        return bool(self.py_obj)

    def __getitem__(self, key: Any) -> Any:
        key = key.py_obj if isinstance(key, PythonObject) else key
        result = self.py_obj[key]
        # Return mutable containers raw so in-place mutations affect the parent
        if type(result) in (list, dict):
            return result
        return python_to_el(result)

    def __setitem__(self, key: Any, value: Any) -> None:
        key = key.py_obj if isinstance(key, PythonObject) else key
        value = value.py_obj if isinstance(value, PythonObject) else value
        self.py_obj[key] = value

    def __delitem__(self, key: Any) -> None:
        key = key.py_obj if isinstance(key, PythonObject) else key
        del self.py_obj[key]

    def __contains__(self, item: Any) -> bool:
        item = item.py_obj if isinstance(item, PythonObject) else item
        return item in self.py_obj

    # Remaining binary operators the wrapped Python object's own class
    # may support (e.g. Counter.__sub__/__and__/__or__, set-like types'
    # bitwise ops) - generated generically rather than one-by-one, each
    # just delegating to the real Python operator on the unwrapped
    # value and re-wrapping the result.
    def _binop(name):
        import operator as _op
        pyop = getattr(_op, name)
        def method(self, other):
            other_raw = other.py_obj if isinstance(other, PythonObject) else other
            return python_to_el(pyop(self.py_obj, other_raw))
        method.__name__ = f'__{name}__'
        return method

    def _rbinop(name):
        import operator as _op
        pyop = getattr(_op, name)
        def method(self, other):
            other_raw = other.py_obj if isinstance(other, PythonObject) else other
            return python_to_el(pyop(other_raw, self.py_obj))
        method.__name__ = f'__r{name}__'
        return method

    __sub__ = _binop('sub')
    __rsub__ = _rbinop('sub')
    __mul__ = _binop('mul')
    __rmul__ = _rbinop('mul')
    __floordiv__ = _binop('floordiv')
    __rfloordiv__ = _rbinop('floordiv')
    __mod__ = _binop('mod')
    __rmod__ = _rbinop('mod')
    __pow__ = _binop('pow')
    __rpow__ = _rbinop('pow')
    __and__ = _binop('and_')
    __rand__ = _rbinop('and_')
    __or__ = _binop('or_')
    __ror__ = _rbinop('or_')
    __xor__ = _binop('xor')
    __rxor__ = _rbinop('xor')
    __lshift__ = _binop('lshift')
    __rlshift__ = _rbinop('lshift')
    __rshift__ = _binop('rshift')
    __rrshift__ = _rbinop('rshift')
    __lt__ = _binop('lt')
    __le__ = _binop('le')
    __gt__ = _binop('gt')
    __ge__ = _binop('ge')

    del _binop, _rbinop


class PythonFunction:
    """Wrapper for Python functions"""

    def __init__(self, func_name: str, py_func: Any, module_name: str = ""):
        self.func_name = func_name
        self.py_func = py_func
        self.module_name = module_name

    def __call__(self, interp: Any, args: List[Any], kwargs: dict | None = None) -> Any:
        """Call Python function with EL arguments"""
        # A function tagged _el_raw_args (e.g. pickle.dumps/loads, which
        # need to see real ELInstance objects to round-trip class
        # identity rather than the lossy dict-of-fields el_to_python
        # normally reduces them to) receives/returns EL values as-is,
        # with no conversion in either direction.
        if getattr(self.py_func, '_el_raw_args', False):
            try:
                return self.py_func(interp, *args, **(kwargs or {}))
            except Exception as e:
                raise _wrap_ffi_call_error(self.func_name, e)
        # Convert EL arguments to Python
        py_args = [el_to_python(arg) for arg in args]
        py_kwargs = {k: el_to_python(v) for k, v in (kwargs or {}).items()}

        try:
            # Call Python function
            result = self.py_func(*py_args, **py_kwargs)
            # Convert result back to EL
            return python_to_el(result)
        except Exception as e:
            raise _wrap_ffi_call_error(self.func_name, e)

    def __repr__(self) -> str:
        # A wrapped callable object with its own custom __repr__ (e.g.
        # functools.partial, a class instance overriding __call__) should
        # show that repr rather than this generic wrapper's, matching
        # CPython's behavior for the underlying object.
        if type(self.py_func).__repr__ is not object.__repr__:
            return repr(self.py_func)
        return f"<PythonFunction '{self.func_name}'>"

    def __getattr__(self, name: str) -> Any:
        # Proxy attribute access through to the wrapped Python callable
        # (e.g. a decorator-produced object exposing .cache_info()/
        # .cache_clear(), like functools.lru_cache's return value) -
        # only consulted when normal lookup (func_name/py_func/module_name)
        # already failed, so it never shadows this wrapper's own attrs.
        try:
            val = getattr(self.py_func, name)
        except AttributeError:
            raise AttributeError(name) from None
        if callable(val):
            return PythonFunction(name, val)
        return python_to_el(val)

    def set_attr(self, name: str, value: Any) -> None:
        # Attribute assignment on the wrapper must reach the wrapped
        # Python object itself, mirroring __getattr__'s read proxying -
        # e.g. a sqlite3.Connection (callable, so wrapped as
        # PythonFunction rather than PythonObject) has its
        # .row_factory assigned before .cursor(); storing it on the
        # wrapper instead made the connection keep its default
        # row_factory of None, so fetchone() returned plain tuples
        # instead of sqlite3.Row rows.
        setattr(self.py_func, name, el_to_python(value))


class PythonMethod:
    """Wrapper for Python methods (bound to an object)"""

    def __init__(self, method_name: str, py_method: Any, owner: PythonObject):
        self.method_name = method_name
        self.py_method = py_method
        self.owner = owner

    def __call__(self, interp: Any, args: List[Any], kwargs: dict | None = None) -> Any:
        """Call Python method with EL arguments"""
        # Convert EL arguments to Python
        py_args = [el_to_python(arg) for arg in args]
        py_kwargs = {k: el_to_python(v) for k, v in (kwargs or {}).items()}

        try:
            # Call Python method
            result = self.py_method(*py_args, **py_kwargs)
            # Convert result back to EL
            return python_to_el(result)
        except Exception as e:
            raise _wrap_ffi_call_error(self.method_name, e)

    def __repr__(self) -> str:
        return f"<PythonMethod '{self.method_name}'>"


class _ELFileAdapter:
    """Lets a real Python FFI call (zipfile.ZipFile, pickle.dump(), ...)
    treat an EL-native file-like object (e.g. io.el's pure-EL
    StringIO/BytesIO, what io.StringIO()/io.BytesIO() actually return)
    the same way it would a genuine Python file handle. Without this,
    el_to_python's normal ELInstance branch flattens such an object to a
    plain dict of its fields before the FFI call ever runs, silently
    losing its .read()/.write()/.seek()/... methods entirely - raised
    either as a missing-attribute error (dicts have no .write) or, when
    the method is found via plain Python attribute access on the
    ELInstance itself (which also exposes EL methods that way), a
    TypeError from calling a bound EL method with a plain Python call
    (EL methods take (interp, args), not *args directly)."""

    _METHODS = ('read', 'write', 'readline', 'readlines', 'seek', 'tell',
                'seekable', 'writable', 'readable', 'close', 'flush', 'getvalue')

    def __init__(self, interp, el_obj):
        self._interp = interp
        self._el_obj = el_obj

    def __getattr__(self, name):
        if name not in self._METHODS:
            raise AttributeError(name)
        try:
            fn = self._el_obj.get_attr(name)
        except Exception:
            raise AttributeError(name) from None

        def call(*args):
            return fn(self._interp, list(args))
        return call

    def __iter__(self):
        return iter(self._el_obj.get_attr('readlines')(self._interp, []))


def _el_file_adapter(value):
    """Return an _ELFileAdapter for `value` if it's an EL-native
    file-like object (has a read or write method and an attached
    interpreter reference), else None."""
    interp = getattr(value, '_interp', None)
    if interp is None:
        return None
    for name in ('read', 'write'):
        try:
            if callable(value.get_attr(name)):
                return _ELFileAdapter(interp, value)
        except Exception:
            continue
    return None


# Type conversion functions

def el_to_python(value: Any) -> Any:
    """Convert EL value to Python value"""
    # None/null
    if value is None:
        return None

    # Primitives (int, float, complex, str, bool, bytes, bytearray) pass through
    if isinstance(value, (int, float, complex, str, bool, bytes, bytearray)):
        return value

    # Lists: keep the same object identity when no element changes on
    # conversion (so Python functions that mutate the list - heapq,
    # bisect.insort, etc. - mutate the caller's actual EL list); when an
    # element does need conversion (e.g. an ELInstance -> dict), return a
    # converted copy instead of replacing the caller's elements in place,
    # which used to permanently corrupt the original list's objects.
    if isinstance(value, list):
        converted = [el_to_python(v) for v in value]
        if all(c is o for c, o in zip(converted, value)):
            return value
        return converted

    # Dicts: same copy-on-change rule as lists above.
    if isinstance(value, dict):
        # Check if it's a module dict (has __name__)
        if '__name__' in value and '__file__' in value:
            # It's an EL module, not a regular dict
            return value
        converted_d = {}
        changed = False
        for k, v in value.items():
            cv = el_to_python(v)
            if cv is not v:
                changed = True
            converted_d[k] = cv
        return converted_d if changed else value

    # Tuples
    if isinstance(value, tuple):
        return tuple(el_to_python(item) for item in value)

    # Sets
    if isinstance(value, set):
        return {el_to_python(item) for item in value}

    # Python objects already wrapped
    if isinstance(value, PythonObject):
        return value.py_obj

    # EL class instances - convert fields to dict
    from .interpreter import ELInstance
    if isinstance(value, ELInstance):
        file_adapter = _el_file_adapter(value)
        if file_adapter is not None:
            return file_adapter
        # os.PathLike support: an EL class implementing __fspath__ (the
        # common "custom path-like object" protocol consumed natively
        # by os.path.*/shutil.*/open()/etc.) should convert to that
        # string/bytes result, not get flattened to its field dict -
        # otherwise every such stdlib call crashes with "path should be
        # string, bytes, os.PathLike or integer, not dict".
        interp = getattr(value, '_interp', None)
        if interp is not None:
            try:
                fspath_method = value.get_attr('__fspath__', _type_only=True)
            except Exception:
                fspath_method = None
            if callable(fspath_method):
                from .interpreter import _MISSING as _FSPATH_MISSING
                result = interp._try_dunder(value, '__fspath__', [])
                if result is not _FSPATH_MISSING:
                    return result
            # __index__ support: an EL class implementing __index__ (the
            # protocol native Python code uses via PyNumber_Index, e.g.
            # struct.pack('B', obj)) should convert to that int result,
            # not get flattened to its field dict - otherwise such calls
            # crash with "required argument is not an integer" instead
            # of using the custom conversion, matching real Python's
            # struct.pack('B', obj) on an object defining __index__.
            try:
                index_method = value.get_attr('__index__', _type_only=True)
            except Exception:
                index_method = None
            if callable(index_method):
                from .interpreter import _MISSING as _INDEX_MISSING, _check_index_result
                result = interp._try_dunder(value, '__index__', [])
                if result is not _INDEX_MISSING:
                    return _check_index_result(result)
        if value.fields:
            return {k: el_to_python(v) for k, v in value.fields.items()}
        return {}

    # EL's builtin-type callables (int(), str(), list(), ...) are bare
    # Python functions tagged with `_python_type` rather than real type
    # objects (so they work as e.g. collections.defaultdict(list)
    # factories) - unwrap to the real type here so passing e.g. `int` to
    # a Python API expecting an actual class (functools.singledispatch's
    # register(cls), isinstance-like APIs, ...) works as intended.
    if callable(value) and not isinstance(value, type):
        python_type = getattr(value, '_python_type', None)
        if python_type is not None:
            return python_type

    # Default: pass through
    return value


def python_to_el(value: Any) -> Any:
    """Convert Python value to EL value"""
    # None
    if value is None:
        return None

    # Primitives (int, float, complex, str, bool, bytes, bytearray) pass through
    if isinstance(value, (int, float, complex, str, bool, bytes, bytearray)):
        return value

    # Lists
    if isinstance(value, list):
        return [python_to_el(item) for item in value]

    # Namedtuples (tuple subclasses with a _fields attribute, e.g.
    # inspect.FullArgSpec, os.stat_result, time.struct_time) and C
    # structseqs that have no _fields but still carry named-field
    # attribute access (e.g. sys.version_info - a tuple subclass
    # without _fields) keep that field-name access, repr, and
    # tuple-style comparison by staying wrapped as a PythonObject,
    # rather than being flattened into a plain EL list (which would
    # silently discard every field name and break `>=`/`<` comparisons
    # against a literal tuple, since a plain EL list can't compare
    # against a tuple at all).
    if isinstance(value, tuple) and type(value) is not tuple:
        return PythonObject(value, type(value).__name__)

    # Tuples -> EL lists (EL doesn't distinguish tuple from list in some contexts)
    if isinstance(value, tuple):
        return [python_to_el(item) for item in value]

    # Dicts (plain only — subclasses like Counter/defaultdict become PythonObject)
    if type(value) is dict:
        return {k: python_to_el(v) for k, v in value.items()}

    # Sets
    if isinstance(value, set):
        return {python_to_el(item) for item in value}

    # A real class/type (including an ABCMeta-based abstract class like
    # numbers.Integral) passes through unwrapped, so it stays usable with
    # isinstance()/issubclass() (which require their second argument to
    # actually be a type) - checked before the callable-wrapping branch
    # below, since every class is itself callable (constructing an
    # instance) and would otherwise be wrongly wrapped as a PythonFunction.
    if isinstance(value, type):
        return value

    # EL-native callables (e.g. a Function returned unchanged by a real
    # Python decorator like functools.wraps/lru_cache's pass-through,
    # which el_to_python let through untouched on the way in) must stay
    # as-is rather than being re-wrapped as a PythonFunction - otherwise
    # calling it would go through the FFI argument-conversion calling
    # convention instead of EL's own (interp, args) convention, breaking
    # the call entirely (wrong arg shapes, since el_to_python would
    # flatten e.g. a *args tuple into individual positional args).
    from .interpreter import Function as _EL_Function, AsyncFunction as _EL_AsyncFunction, \
        GeneratorFunction as _EL_GeneratorFunction, AsyncGeneratorFunction as _EL_AsyncGeneratorFunction, \
        BuiltinFunction as _EL_BuiltinFunction, ELClass as _EL_ELClass
    if isinstance(value, (_EL_Function, _EL_AsyncFunction, _EL_GeneratorFunction,
                           _EL_AsyncGeneratorFunction, _EL_BuiltinFunction, _EL_ELClass,
                           PythonFunction, PythonMethod)):
        return value

    # EL's own descriptor-protocol wrapper objects (property/
    # staticmethod/classmethod/cached_property) - e.g. a real Python
    # decorator like `functools.cached_property` delegating straight to
    # EL's own global `cached_property` factory and returning its
    # result unchanged - must also stay as-is: the interpreter's
    # attribute-access dispatch specifically isinstance()-checks for
    # these types on a class attribute, so wrapping one as a generic
    # PythonFunction (since they're all callable, used as decorator
    # factories) would make it invisible to that dispatch entirely.
    from .builtins import PropertyDescriptor as _EL_PropertyDescriptor, \
        StaticMethodDescriptor as _EL_StaticMethodDescriptor, \
        ClassMethodDescriptor as _EL_ClassMethodDescriptor
    if isinstance(value, (_EL_PropertyDescriptor, _EL_StaticMethodDescriptor, _EL_ClassMethodDescriptor)):
        return value

    # Functions and methods - wrap them
    if isfunction(value) or ismethod(value) or callable(value):
        return PythonFunction(getattr(value, '__name__', 'anonymous'), value)

    # Coroutines - pass through for async/await support
    if hasattr(value, '__await__'):
        return value

    # Python objects - wrap them
    if hasattr(value, '__class__') and not isinstance(value, type):
        # It's an instance of some Python class
        return PythonObject(value)

    # Default: pass through
    return value


def import_python_module(module_name: str) -> PythonModule:
    """
    Import a Python module and return a wrapped version.

    Args:
        module_name: Dotted module name (e.g., 'json', 'os.path', 'collections.abc')

    Returns:
        PythonModule wrapper

    Raises:
        ImportError: If module cannot be imported
    """
    try:
        py_module = importlib.import_module(module_name)
        return PythonModule(module_name, py_module)
    except ImportError as e:
        raise ImportError(f"Cannot import Python module '{module_name}': {e}")
    except Exception as e:
        raise RuntimeError(f"Error importing Python module '{module_name}': {e}")


# Builtin FFI functions for EL

def ffi_import(interp: Any, args: List[Any], kwargs: Dict[str, Any]) -> Any:
    """
    Builtin function: py_import(module_name)

    Import a Python module and return it.
    """
    if len(args) != 1:
        from .interpreter import RuntimeErrorEL
        raise RuntimeErrorEL("py_import() takes exactly 1 argument")

    module_name = args[0]
    if not isinstance(module_name, str):
        from .interpreter import RuntimeErrorEL
        raise RuntimeErrorEL("py_import() requires a string argument")

    try:
        return import_python_module(module_name)
    except Exception as e:
        from .interpreter import RuntimeErrorEL
        raise RuntimeErrorEL(str(e))


def ffi_type(interp: Any, args: List[Any], kwargs: Dict[str, Any]) -> Any:
    """
    Builtin function: py_type(obj)

    Get the Python type of an object.
    """
    if len(args) != 1:
        from .interpreter import RuntimeErrorEL
        raise RuntimeErrorEL("py_type() takes exactly 1 argument")

    obj = el_to_python(args[0])
    return str(type(obj).__name__)


def ffi_isinstance(interp: Any, args: List[Any], kwargs: Dict[str, Any]) -> Any:
    """
    Builtin function: py_isinstance(obj, type_name)

    Check if an object is an instance of a type.
    """
    if len(args) != 2:
        from .interpreter import RuntimeErrorEL
        raise RuntimeErrorEL("py_isinstance() takes exactly 2 arguments")

    obj = el_to_python(args[0])
    type_name = args[1]

    if not isinstance(type_name, str):
        from .interpreter import RuntimeErrorEL
        raise RuntimeErrorEL("py_isinstance() requires type_name as string")

    # Map common type names
    type_map = {
        'int': int,
        'float': float,
        'str': str,
        'bool': bool,
        'list': list,
        'dict': dict,
        'tuple': tuple,
        'set': set,
        'NoneType': type(None),
    }

    if type_name in type_map:
        return isinstance(obj, type_map[type_name])

    # Try to get the type from builtins or sys.modules
    try:
        if hasattr(__builtins__, type_name):
            py_type = getattr(__builtins__, type_name)
            return isinstance(obj, py_type)
    except:
        pass

    return False


def ffi_dir(interp: Any, args: List[Any], kwargs: Dict[str, Any]) -> Any:
    """
    Builtin function: py_dir(obj)

    Get list of attributes on a Python object.
    """
    if len(args) != 1:
        from .interpreter import RuntimeErrorEL
        raise RuntimeErrorEL("py_dir() takes exactly 1 argument")

    obj = args[0]

    # Unwrap if it's a Python wrapper
    if isinstance(obj, PythonObject):
        obj = obj.py_obj
    elif isinstance(obj, PythonModule):
        obj = obj.py_module

    try:
        return dir(obj)
    except Exception as e:
        from .interpreter import RuntimeErrorEL
        raise RuntimeErrorEL(f"Error calling dir(): {e}")
