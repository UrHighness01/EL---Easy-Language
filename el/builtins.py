from __future__ import annotations

from typing import Any, List, cast
import json
import time
import os
import io

_MISSING = object()  # sentinel for getattr default
_ARG_UNSET = object()  # sentinel distinguishing omitted builtin args from None

# Set by install_builtins() to the exact dict instance used as EL's
# global `object` - lets other code (e.g. ELClass.__bases__) refer to
# it by identity without needing an Env reference.
_OBJECT_BASE_SENTINEL: Any = None


def _el_check_intlike_result(r: Any, dunder: str = "__index__") -> int:
    """Validate an EL __index__/__int__ dunder's return value the way
    CPython does: it must be a real int, not a value merely coercible
    with int() (e.g. "3" or 3.7), which previously got silently coerced
    by int(r) in range()/bin()/hex()/oct()/chr()."""
    from .interpreter import _display_type_name as _dtn
    if not isinstance(r, int) or isinstance(r, bool):
        raise TypeError(f"{dunder} returned non-int (type {_dtn(r)})")
    return r


class _ObjectBaseDict(dict):
    """EL's global `object` is a plain dict of default dunders so that
    `class Foo(object):` works as a no-op base - but a bare dict's own
    repr leaked its internal dunder-keys-to-functions contents whenever
    it showed up nested inside another repr (e.g. inside a __mro__ or
    __bases__ tuple), instead of printing like the class it represents.
    """

    def __repr__(self) -> str:
        return "<class 'object'>"


class ELFile:
    """File object returned by EL's open(). Wraps Python's file/BytesIO/StringIO.

    Supports context manager protocol (__enter__/__exit__) compatible with EL's
    with-statement, which calls __enter__() and __exit__(exc_or_none) as plain
    Python callables.
    """

    def __init__(self, path: str, mode: str, encoding: str):
        self._path = path
        self._mode = mode
        self._encoding = encoding
        binary = "b" in mode
        if binary:
            self._file = open(path, mode)
        else:
            self._file = open(path, mode, encoding=encoding)
        self._binary = binary

    def __enter__(self):
        return self

    def __exit__(self, exc_or_none=None):
        self.close()
        return False

    def read(self, size=-1):
        if size == -1:
            return self._file.read()
        return self._file.read(size)

    def readline(self):
        return self._file.readline()

    def readlines(self):
        return self._file.readlines()

    def write(self, data):
        return self._file.write(data)

    def writelines(self, lines):
        return self._file.writelines(lines)

    def close(self):
        if not self._file.closed:
            self._file.close()

    def seek(self, offset, whence=0):
        return self._file.seek(offset, whence)

    def tell(self):
        return self._file.tell()

    def flush(self):
        return self._file.flush()

    @property
    def closed(self):
        return self._file.closed

    @property
    def name(self):
        return self._path

    def __iter__(self):
        return self._file.__iter__()

    def __next__(self):
        return self._file.__next__()

    def __repr__(self):
        return f"<ELFile '{self._path}' mode='{self._mode}'>"


# Descriptor protocol support - property, staticmethod, classmethod
class PropertyDescriptor:
    """Implements Python's property descriptor protocol."""
    _el_decorator_convention = True
    def __repr__(self):
        return f"<property object at {hex(id(self))}>"

    @property
    def __isabstractmethod__(self):
        # Lets `@property @abstractmethod def x(): ...` (or
        # `abstractproperty(f)`) actually be detected as abstract by
        # abc.el's ABC.__new__, which checks hasattr(attr,
        # "__isabstractmethod__") on each class attribute - without
        # this, a PropertyDescriptor never exposed it at all, even
        # though its wrapped fget does, so an abstract property was
        # silently never enforced.
        return bool(getattr(self.fget, '__isabstractmethod__', False))

    def __init__(self, fget=None, fset=None, fdel=None, doc=None):
        self.fget = fget
        self.fset = fset
        self.fdel = fdel
        self.__doc__ = doc if doc is not None else (fget.__doc__ if hasattr(fget, '__doc__') and fget else None)
        # Create setter/getter/deleter decorator instances immediately,
        # all using EL's (interp, args) calling convention, since
        # `@prop.setter`/`@prop.getter`/`@prop.deleter` are applied as
        # EL decorators, not called as plain Python methods.
        self.setter = self._create_field_decorator('fset')
        self.getter = self._create_field_decorator('fget')
        self.deleter = self._create_field_decorator('fdel')

    def _create_field_decorator(self, field_name: str):
        """Create a decorator that replaces one of fget/fset/fdel (EL
        callable convention), returning a new PropertyDescriptor with
        that field swapped in - e.g. @prop.setter captures the function
        it decorates as the new fset."""
        parent_prop = self  # Capture reference to avoid 'self' confusion

        class _FieldDecorator:
            _el_decorator_convention = True
            def __init__(self, prop, field_name):
                self.prop = prop
                self.field_name = field_name

            def __call__(self, interp, args):
                if len(args) != 1:
                    raise RuntimeError(f"{self.field_name} decorator takes exactly one argument")
                kwargs = {'fget': self.prop.fget, 'fset': self.prop.fset,
                          'fdel': self.prop.fdel, 'doc': self.prop.__doc__}
                kwargs[self.field_name] = args[0]
                return PropertyDescriptor(**kwargs)

        return _FieldDecorator(parent_prop, field_name)

    def __call__(self, interp, args, kwargs=None):
        """EL calling convention - used when @property decorates a function,
        or when called directly as property(fget, fset, fdel, doc) or with
        any of those as keywords, matching real Python's property()
        constructor signature."""
        kwargs = kwargs or {}
        names = ['fget', 'fset', 'fdel', 'doc']
        if len(args) > len(names):
            raise TypeError(
                f"property() takes at most 4 arguments ({len(args)} given)"
            )
        values = {'fget': self.fget, 'fset': self.fset, 'fdel': self.fdel, 'doc': self.__doc__}
        for name, val in zip(names, args):
            values[name] = val
        for name in names:
            if name in kwargs:
                values[name] = kwargs[name]
        return PropertyDescriptor(**values)


class CachedPropertyDescriptor(PropertyDescriptor):
    """Implements functools.cached_property: like a read-only property,
    but the interpreter's attribute-access site (where this type is
    specifically checked for, since isinstance(obj, CachedPropertyDescriptor)
    is more specific than the PropertyDescriptor check it inherits from)
    caches the computed value into the instance's own fields dict after
    the first access, so later lookups hit the plain instance-attribute
    fast path instead of recomputing - matching Python's
    cached_property, which is deliberately a non-data descriptor for
    exactly this reason."""
    def __init__(self, fget=None):
        super().__init__(fget=fget)

    def __call__(self, interp, args):
        if len(args) != 1:
            raise RuntimeError("cached_property() takes exactly one argument")
        return CachedPropertyDescriptor(fget=args[0])


class StaticMethodDescriptor:
    """Implements Python's staticmethod descriptor protocol."""
    _el_decorator_convention = True
    def __repr__(self):
        return f"<staticmethod object at {hex(id(self))}>"

    def __init__(self, func=None):
        self.func = func
        self.__doc__ = func.__doc__ if func and hasattr(func, '__doc__') else None

    @property
    def __func__(self):
        # Matches real Python's staticmethod.__func__ naming (this
        # class's own `.func` predates that convention).
        return self.func

    @property
    def __isabstractmethod__(self):
        return bool(getattr(self.func, '__isabstractmethod__', False))

    def __call__(self, interp, args):
        """EL calling convention - used when @staticmethod decorates a function."""
        if self.func is None:
            # The shared factory instance: staticmethod(f) builds the
            # descriptor (used both directly and as the @staticmethod
            # decorator).
            if len(args) != 1:
                raise TypeError(f"staticmethod expected 1 argument, got {len(args)}")
            return StaticMethodDescriptor(func=args[0])
        # A constructed staticmethod object is callable (Python 3.10+):
        # staticmethod(f)(*args) calls f(*args).
        return interp._invoke_el_callable_native(self.func, list(args))


class ClassMethodDescriptor:
    """Implements Python's classmethod descriptor protocol."""
    _el_decorator_convention = True
    def __repr__(self):
        return f"<classmethod object at {hex(id(self))}>"

    def __init__(self, func=None):
        self.func = func
        self.__doc__ = func.__doc__ if func and hasattr(func, '__doc__') else None

    @property
    def __func__(self):
        return self.func

    @property
    def __isabstractmethod__(self):
        return bool(getattr(self.func, '__isabstractmethod__', False))

    def __call__(self, interp, args):
        """EL calling convention - used when @classmethod decorates a function."""
        if self.func is None:
            # The shared factory instance: classmethod(f).
            if len(args) != 1:
                raise TypeError(f"classmethod expected 1 argument, got {len(args)}")
            return ClassMethodDescriptor(func=args[0])
        # Real classmethod objects are not callable.
        raise TypeError("'classmethod' object is not callable")


def install_builtins(env):
    import math

    def _reject_kwargs(kwargs, name):
        # CPython's positional-only builtins (len/next/iter/absent-keyword
        # ones like repr/id/ascii/callable/abs/isinstance/issubclass/
        # filter/reduce/dir) all reject keyword arguments with TypeError
        # instead of silently ignoring them. Silently dropping them was
        # especially wrong for next(iterator, default=9) - the default was
        # ignored - and iter(obj, sentinel=2) - the sentinel was ignored,
        # producing a plain iterator instead of an error.
        if kwargs:
            raise TypeError(f"{name}() takes no keyword arguments")

    # Late import here to avoid circular import issues during module load
    try:
        from .interpreter import BuiltinFunction as _BuiltinFunction
    except Exception:
        _BuiltinFunction = None  # type: ignore

    def builtin_print(*args: Any) -> None:
        print(*args)

    def _print_impl(interp, args, kwargs):
        sep = kwargs.pop('sep', ' ')
        end = kwargs.pop('end', '\n')
        file = kwargs.pop('file', None)
        flush = kwargs.pop('flush', False)
        if kwargs:
            bad = next(iter(kwargs))
            raise TypeError(f"print() got an unexpected keyword argument '{bad}'")
        if sep is None:
            sep = ' '
        elif not isinstance(sep, str):
            raise TypeError(
                f"sep must be None or a string, not {type(sep).__name__}"
            )
        if end is None:
            end = '\n'
        elif not isinstance(end, str):
            raise TypeError(
                f"end must be None or a string, not {type(end).__name__}"
            )
        if file is None:
            # contextlib.redirect_stdout(buf) pushes `buf` here for the
            # duration of its `with` block - EL's own `import sys` gives
            # back a plain EL dict snapshot of the real sys module, not
            # a live binding, so reassigning sys.stdout inside EL code
            # can't actually redirect Python's own print() the way real
            # Python's redirect_stdout relies on. This stack is the
            # bridge: print() with no explicit file= consults it first.
            redirect_stack = getattr(interp, '_stdout_redirect_stack', None)
            if redirect_stack:
                file = redirect_stack[-1]
        from .interpreter import (
            ELInstance as _ELInst, ELClass as _ELCls,
            _MISSING as _DUNDER_MISSING, _display_type_name as _dtn,
        )
        def _el_str(v):
            if isinstance(v, _ELInst):
                r = interp._try_dunder(v, '__str__', [])
                if r is not _DUNDER_MISSING:
                    if not isinstance(r, str):
                        raise TypeError(f"__str__ returned non-string (type {_dtn(r)})")
                    return r
                r = interp._try_dunder(v, '__repr__', [])
                if r is not _DUNDER_MISSING:
                    if not isinstance(r, str):
                        raise TypeError(f"__repr__ returned non-string (type {_dtn(r)})")
                    return r
                return f"<{v.cls.name} object at {hex(id(v))}>"
            if isinstance(v, _ELCls):
                # A classmethod __repr__ declared directly on the class
                # (e.g. enum.el's Enum.__repr__, matching real Python's
                # EnumMeta.__repr__) must make `print(SomeEnum)` show
                # "<enum 'SomeEnum'>" too, not just str()/repr() called
                # on it explicitly.
                r = interp._try_class_dunder(v, '__repr__', [])
                if r is not _DUNDER_MISSING:
                    if not isinstance(r, str):
                        raise TypeError(f"__repr__ returned non-string (type {_dtn(r)})")
                    return r
            # Builtin-type wrapper functions (list/set/tuple/frozenset/
            # bytes/bytearray/...) are kept as bare callables (so they
            # work as e.g. `collections.defaultdict(list)` factories) but
            # tagged with the real type via `_python_type`, so they should
            # still *print* like that type rather than like a function.
            if callable(v) and not isinstance(v, type):
                python_type = getattr(v, '_python_type', None)
                if python_type is not None:
                    return f"<class '{python_type.__name__}'>"
            # A builtin EL exception instance (e.g. `print(ValueError("a"))`,
            # before it's ever raised/caught) is a plain {'__type__':
            # ExceptionClass, 'value': ...} dict - print it as its
            # message, matching Python's str(ValueError("a")) == "a",
            # not the dict's own repr.
            if isinstance(v, dict) and '__type__' in v and 'value' in v:
                value = v['value']
                return '' if value is None else str(value)
            # EL's global `object` - also a plain dict (of default
            # dunders, so `class Foo(object):` works as a no-op base) -
            # must print like the class it represents instead of
            # leaking its internal dunder-keys-to-functions dict repr.
            if isinstance(v, dict) and v.get('__is_object_base__'):
                return "<class 'object'>"
            from .interpreter import _ModuleDict as _ModDict4
            if isinstance(v, _ModDict4):
                name = v.get('__name__', '?')
                path = v.get('__file__')
                return f"<module '{name}' from '{path}'>" if path else f"<module '{name}' (built-in)>"
            return str(v)
        out_args = [_el_str(a) for a in args]
        if isinstance(file, _ELInst):
            # EL class instances (e.g. pure io.StringIO) exposing write()
            # via EL's calling convention.
            text = sep.join(out_args) + end
            interp._try_dunder(file, 'write', [text])
            if flush:
                interp._try_dunder(file, 'flush', [])
        else:
            print_kw = {'sep': sep, 'end': end, 'flush': bool(flush)}
            if file is not None:
                # A PythonObject (e.g. sys.stderr/sys.stdout, crossing
                # the FFI boundary wrapped rather than passed through)
                # has no real Python `.write` of its own - unwrap to
                # the real file object it wraps, matching real Python's
                # print(..., file=sys.stderr) exactly instead of
                # crashing with "'PythonObject' object has no attribute
                # 'write'".
                from .ffi import PythonObject as _PyObj
                print_kw['file'] = file.py_obj if isinstance(file, _PyObj) else file
            print(*out_args, **print_kw)

    def builtin_len(x: Any) -> int:
        return len(x)

    def builtin_range(*args: Any) -> List[int]:
        # Like real Python's range(), each bound must go through
        # __index__ (falling back to __int__) for a custom int-like
        # ELInstance - plain Python int() on one just raises a "not a
        # real number" TypeError since ELInstance has no native Python
        # __int__/__index__ dunder of its own. For plain values,
        # _el_index() uses operator.index(): int() silently truncated
        # floats (range(2.9) -> [0, 1]) and parsed numeric strings
        # (range("3") -> [0, 1, 2]) where real Python raises TypeError.
        return list(range(*[_el_index(a) for a in args]))

    def builtin_int(x: Any) -> int:
        return int(x)

    def builtin_float(x: Any) -> float:
        return float(x)

    def builtin_str(x: Any) -> str:
        # A builtin EL exception instance (e.g. `ValueError("a")`, before
        # it's ever raised/caught) is a plain {'__type__': ExceptionClass,
        # 'value': ...} dict - str() on it must give the message itself
        # (matching Python's str(ValueError("a")) == "a"), not the dict's
        # own repr, which leaked '__type__'/'value' keys verbatim.
        if isinstance(x, dict) and '__type__' in x and 'value' in x:
            value = x['value']
            return '' if value is None else str(value)
        if isinstance(x, dict) and x.get('__is_object_base__'):
            return "<class 'object'>"
        return str(x)

    def builtin_input(prompt: Any = "") -> str:
        return input(str(prompt))

    # Simple utilities
    def builtin_sum(x: Any, start: Any = 0) -> Any:
        return sum(x, start)

    def _sum_impl(interp, args, kwargs):
        # CPython: sum(iterable, /, start=0). The iterable is
        # positional-only, and extra positional or unknown keyword
        # arguments raise TypeError instead of being silently dropped
        # (sum() previously IndexError'd with no args, ignored a third
        # positional arg, and ignored bogus keywords).
        unexpected = [k for k in kwargs if k != 'start']
        if unexpected:
            raise TypeError(f"sum() got an unexpected keyword argument '{unexpected[0]}'")
        if not args:
            raise TypeError("sum() takes at least 1 positional argument (0 given)")
        if len(args) > 2:
            raise TypeError(f"sum() takes at most 2 arguments ({len(args)} given)")
        if len(args) > 1 and 'start' in kwargs:
            raise TypeError("sum() got multiple values for argument 'start'")
        x = args[0]
        start = args[1] if len(args) > 1 else kwargs.get('start', 0)
        from .interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
        items = list(interp._to_iterable(x))
        if any(isinstance(v, _ELInst) for v in items) or isinstance(start, _ELInst):
            acc = start
            for v in items:
                if isinstance(acc, _ELInst):
                    r = interp._try_dunder(acc, '__add__', [v])
                    if r is not _DUNDER_MISSING:
                        acc = r
                        continue
                if isinstance(v, _ELInst):
                    r = interp._try_dunder(v, '__radd__', [acc])
                    if r is not _DUNDER_MISSING:
                        acc = r
                        continue
                acc = acc + v
            return acc
        return builtin_sum(items, start)

    def builtin_min(*args: Any) -> Any:
        return min(*args) if len(args) != 1 else min(args[0])

    def builtin_max(*args: Any) -> Any:
        return max(*args) if len(args) != 1 else max(args[0])

    def _make_minmax_impl(python_func):
        def impl(interp, args, kwargs):
            name = python_func.__name__
            if not args:
                raise TypeError(f"{name} expected at least 1 argument, got 0")
            unexpected = [k for k in kwargs if k not in ('key', 'default')]
            if unexpected:
                raise TypeError(f"{name}() got an unexpected keyword argument '{unexpected[0]}'")
            key = kwargs.get('key')
            default_given = 'default' in kwargs
            default = kwargs.get('default')
            # Either multiple positional values (min(a, b, c)) or a single
            # iterable (min([a, b, c])) -- 'default' only applies to the
            # single-iterable form, matching Python.
            if len(args) == 1:
                items = list(interp._to_iterable(args[0]))
                if not items:
                    if default_given:
                        return default
                    # A plain Python ValueError (matching real Python's
                    # min([])/max([]) exactly) - not RuntimeError, which
                    # `except ValueError:` around it could never catch.
                    raise ValueError(f"{name}() iterable argument is empty")
            else:
                if default_given:
                    raise TypeError(
                        f"Cannot specify a default for {name}() with multiple positional arguments"
                    )
                items = list(args)
            if key is None:
                try:
                    return python_func(items)
                except TypeError:
                    from .interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
                    if any(isinstance(x, _ELInst) for x in items):
                        import functools as _functools

                        def _cmp(a, b):
                            if isinstance(a, _ELInst):
                                lt = interp._try_dunder(a, '__lt__', [b])
                                if lt is not _DUNDER_MISSING:
                                    return -1 if lt else (1 if interp._try_dunder(b, '__lt__', [a]) is True else 0)
                            if isinstance(b, _ELInst):
                                gt = interp._try_dunder(b, '__lt__', [a])
                                if gt is not _DUNDER_MISSING:
                                    return 1 if gt else -1
                            return -1 if a < b else (1 if a > b else 0)

                        return python_func(items, key=_functools.cmp_to_key(_cmp))
                    raise
            return python_func(items, key=lambda x: _call1(interp, key, x))
        return impl

    # List helpers (functional style to keep syntax simple)
    def builtin_append(lst: Any, item: Any) -> Any:
        lst.append(item)
        return lst

    _POP_NO_DEFAULT = object()

    def builtin_pop(lst: Any, idx: Any = None, default: Any = _POP_NO_DEFAULT) -> Any:
        if idx is None:
            return lst.pop()
        if isinstance(lst, dict):
            if default is _POP_NO_DEFAULT:
                return lst.pop(idx)
            return lst.pop(idx, default)
        return lst.pop(int(idx))

    # String helpers
    def builtin_join(sep: Any, items: Any) -> str:
        return str(sep).join(str(i) for i in items)

    def builtin_split(s: Any, sep: Any = None) -> Any:
        return str(s).split(None if sep is None else str(sep))

    # Additional string utilities
    def builtin_replace(s: Any, old: Any, new: Any) -> str:
        return str(s).replace(str(old), str(new))

    def builtin_strip(s: Any) -> str:
        return str(s).strip()

    def builtin_lstrip(s: Any) -> str:
        return str(s).lstrip()

    def builtin_rstrip(s: Any) -> str:
        return str(s).rstrip()

    def builtin_find(s: Any, sub: Any) -> int:
        return str(s).find(str(sub))

    def builtin_count(s: Any, sub: Any) -> int:
        return str(s).count(str(sub))

    def builtin_upper(s: Any) -> str:
        return str(s).upper()

    def builtin_lower(s: Any) -> str:
        return str(s).lower()

    def builtin_title(s: Any) -> str:
        return str(s).title()

    def builtin_splitlines(s: Any) -> Any:
        return str(s).splitlines()

    def builtin_isdigit(s: Any) -> bool:
        return str(s).isdigit()

    def builtin_isalpha(s: Any) -> bool:
        return str(s).isalpha()

    def builtin_isspace(s: Any) -> bool:
        return str(s).isspace()

    # Dict helpers
    def dict_keys(d: Any) -> Any:
        return list(d.keys())

    def dict_values(d: Any) -> Any:
        return list(d.values())

    def dict_items(d: Any) -> Any:
        return list(d.items())

    def dict_get(d: Any, key: Any, default: Any = None) -> Any:
        try:
            # Prefer mapping semantics if available
            if hasattr(d, 'get'):
                return cast(Any, d).get(key, default)
        except Exception:
            pass
        # Fallbacks
        try:
            return d[key]  # type: ignore[index]
        except Exception:
            return default

    def dict_setdefault(d: Any, key: Any, default: Any = None) -> Any:
        return d.setdefault(key, default)

    def dict_update(d: Any, other: Any) -> Any:
        d.update(other)
        return d

    # Set operations
    def set_union(a: Any, b: Any) -> Any:
        return set(a) | set(b)

    def set_intersection(a: Any, b: Any) -> Any:
        return set(a) & set(b)

    def set_difference(a: Any, b: Any) -> Any:
        return set(a) - set(b)

    def builtin_abs(x: Any) -> Any:
        return abs(x)

    def _abs_impl(interp, args, kwargs):
        _reject_kwargs(kwargs, 'abs')
        if len(args) != 1:
            raise RuntimeError("abs() takes exactly 1 argument")
        x = args[0]
        from .interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
        if isinstance(x, _ELInst):
            r = interp._try_dunder(x, '__abs__', [])
            if r is not _DUNDER_MISSING:
                return r
            raise TypeError(f"bad operand type for abs(): '{x.cls.name}'")
        return abs(x)

    def builtin_enumerate(seq: Any, start: Any = 0) -> Any:
        # Real Python's enumerate() is a lazy iterator advancing its
        # source one step at a time - wrapping it in list() here
        # (same bug as map/filter/zip had) broke next(enumerated) and
        # over-consumed any iterator shared with the caller. Python's
        # own enumerate() is already a proper lazy iterator, so just
        # return it directly instead of materializing it.
        # count must follow the __index__ protocol, not int() coercion:
        # int(start) silently truncated floats (enumerate(seq, 2.9)
        # counted from 2) and parsed numeric strings (enumerate(seq, "2")),
        # where real Python raises TypeError.
        import operator as _operator
        return enumerate(_el_iter_for_builtin(seq), _operator.index(start))

    def builtin_zip(*iterables: Any, strict: bool = False) -> Any:
        # Implemented by hand rather than passing strict= through to
        # Python's native zip(): that keyword only exists from Python
        # 3.10 onward, and passing it at all - even strict=False -
        # raises "zip() takes no keyword arguments" on 3.9, which this
        # project still supports/tests against in CI.
        #
        # A lazy generator (rather than eagerly materializing every
        # argument into a list up front) matters whenever an iterator
        # is shared with the caller: real Python's zip() only pulls
        # each source one step at a time, so a caller still holding
        # one of the iterators sees it advanced by exactly as many
        # elements as zip() actually yielded, not fully drained.
        def _gen():
            iters = [iter(_el_iter_for_builtin(it)) for it in iterables]
            if not iters:
                return
            while True:
                values = []
                exhausted_at = None
                for idx, it in enumerate(iters):
                    try:
                        values.append(next(it))
                    except StopIteration:
                        exhausted_at = idx
                        break
                if exhausted_at is not None:
                    if strict and exhausted_at != 0:
                        # Real Python names exactly how many leading
                        # arguments (1-based) were already pulled
                        # successfully this round before the shorter one
                        # at `exhausted_at` ran out.
                        if exhausted_at == 1:
                            raise ValueError("zip() argument 2 is shorter than argument 1")
                        raise ValueError(
                            f"zip() argument {exhausted_at + 1} is shorter than "
                            f"arguments 1-{exhausted_at}"
                        )
                    if strict and exhausted_at == 0:
                        # The first argument ran out - confirm the others
                        # are also exhausted, matching real Python's own
                        # strict=True check; the first one that still has
                        # an item is reported as the longer one.
                        for idx, it in enumerate(iters[1:], start=1):
                            try:
                                next(it)
                            except StopIteration:
                                continue
                            raise ValueError(
                                f"zip() argument {idx + 1} is longer than argument 1"
                            )
                    return
                yield tuple(values)
        return _gen()

    def builtin_list(x: Any = _ARG_UNSET, /) -> list:
        """Convert an iterable to a list"""
        # Distinguish an omitted argument from an explicitly-passed null
        # (None): CPython's list() == [] but list(None) raises TypeError.
        if x is _ARG_UNSET:
            return []
        # Handle PythonObject wrappers from FFI
        try:
            from .ffi import PythonObject
            if isinstance(x, PythonObject):
                # Try to iterate the underlying Python object
                py_obj: Any = x.py_obj
                return list(py_obj)
        except Exception:
            pass
        # An ELInstance implementing __iter__ isn't natively iterable from
        # Python's point of view (unlike a for-loop or iter()/next(),
        # which already dispatch to __iter__ via the interpreter). list()
        # must stay a bare callable (it's commonly passed as a factory
        # into real Python code, e.g. collections.defaultdict(list)), so
        # it can't take an `interp` parameter directly - it reaches one
        # via the reference stashed on `env` at interpreter construction.
        from .interpreter import ELInstance as _ELI, ELClass as _ELC
        if isinstance(x, (_ELI, _ELC)):
            interp_ref = getattr(env, '_interp_ref', None)
            make_iter = getattr(env, '_el_make_iterable', None)
            if interp_ref is not None and make_iter is not None:
                return list(make_iter(x, interp_ref))
            name = x.cls.name if isinstance(x, _ELI) else x.name
            raise TypeError(f"'{name}' object is not iterable")
        # Type checker doesn't know x is iterable, but we handle it at runtime
        return list(x)  # type: ignore[arg-type]

    def builtin_tuple(x: Any = _ARG_UNSET, /) -> tuple:
        """Convert an iterable to a tuple"""
        # Omitted argument -> (); explicit null follows tuple(None)'s
        # TypeError like CPython instead of silently conflating the two.
        if x is _ARG_UNSET:
            return ()
        from .interpreter import ELInstance as _ELI, ELClass as _ELC
        if isinstance(x, (_ELI, _ELC)):
            interp_ref = getattr(env, '_interp_ref', None)
            make_iter = getattr(env, '_el_make_iterable', None)
            if interp_ref is not None and make_iter is not None:
                return tuple(make_iter(x, interp_ref))
            name = x.cls.name if isinstance(x, _ELI) else x.name
            raise TypeError(f"'{name}' object is not iterable")
        return tuple(x)  # type: ignore[arg-type]

    def builtin_type(x: Any, bases: Any = None, namespace: Any = None) -> Any:
        # Python-style 3-arg form: type(name, bases, namespace) dynamically
        # builds a new class (used by e.g. dataclasses.make_dataclass).
        if bases is not None or namespace is not None:
            from .interpreter import ELClass
            base_cls = None
            extra_bases = []
            if bases:
                base_list = list(bases)
                if base_list:
                    base_cls = base_list[0]
                    extra_bases = base_list[1:]
            attrs = dict(namespace or {})
            # Same class-creation post-processing a `class` statement does:
            # defining __eq__ without __hash__ makes instances unhashable.
            if '__eq__' in attrs and '__hash__' not in attrs:
                attrs['__hash__'] = None
            elcls = ELClass(name=x, base=base_cls, attrs=attrs, extra_bases=extra_bases)
            interp_ref = getattr(env, '_interp_ref', None)
            if interp_ref is not None:
                from .interpreter import ELInstance as _ELInst, Function as _Fn, _c3_mro as _mro
                # __set_name__ hooks for descriptor instances in the namespace
                for attr_name, attr_val in list(attrs.items()):
                    if isinstance(attr_val, _ELInst):
                        interp_ref._try_dunder(attr_val, '__set_name__', [elcls, attr_name])
                # __init_subclass__ hook on the nearest ancestor that defines
                # it, receiving the new class as implicit cls - e.g. Enum's
                # functional API `Enum("C", [...])` builds members through
                # this, as subclassing via `class C(Enum):` does.
                if base_cls is not None or extra_bases:
                    for ancestor in _mro(elcls)[1:]:
                        if '__init_subclass__' in ancestor.attrs:
                            hook = ancestor.attrs['__init_subclass__']
                            if isinstance(hook, _Fn):
                                bound_hook = _Fn(hook.name, hook.params, hook.body, hook.closure)
                                for _a in ("_default_exprs", "vararg", "kwvar", "kwonly_count", "__doc__"):
                                    if hasattr(hook, _a):
                                        setattr(bound_hook, _a, getattr(hook, _a))
                                setattr(bound_hook, '_bound_class_only', elcls)
                                setattr(bound_hook, '_bound_class', ancestor)
                                bound_hook(interp_ref, [])
                            break
            return elcls
        from .interpreter import ELInstance as _ELInst
        if isinstance(x, _ELInst):
            return x.cls
        # A builtin EL exception instance (e.g. `except KeyError as e:`)
        # is now a _ExceptionValue wrapper, not a plain dict - type(e)
        # must return the EL ExceptionClass, not '_ExceptionValue'.
        # (The old dict form is also handled for backward compat.)
        from .interpreter import _ExceptionValue as _EV
        if isinstance(x, _EV):
            return x._exc_dict.get('__type__', type(x).__name__)
        if isinstance(x, dict) and '__type__' in x:
            return x['__type__']
        # An FFI-wrapped real Python object (e.g. ast.parse()'s return
        # value) carries its real object on .py_obj - type(x) on the
        # wrapper itself leaked the internal 'PythonObject' wrapper
        # class name instead of the real type (e.g. 'Module').
        from .ffi import PythonObject as _PyObjForType
        if isinstance(x, _PyObjForType):
            return type(x.py_obj)
        return type(x).__name__

    def _el_iter_for_builtin(x: Any) -> Any:
        """Shared helper for set()/frozenset(): dispatch __iter__ for an
        ELInstance the same way list()/tuple() already do above, since
        they're bare callables too (passed as factories into real Python
        code) and so can't take an `interp` parameter directly."""
        from .interpreter import ELInstance as _ELI
        if isinstance(x, _ELI):
            interp_ref = getattr(env, '_interp_ref', None)
            make_iter = getattr(env, '_el_make_iterable', None)
            if interp_ref is not None and make_iter is not None:
                return make_iter(x, interp_ref)
            raise TypeError(f"'{x.cls.name}' object is not iterable")
        return x

    def builtin_set(x: Any = _ARG_UNSET, /) -> Any:
        if x is _ARG_UNSET:
            return set()
        return set(_el_iter_for_builtin(x))

    def builtin_frozenset(x: Any = _ARG_UNSET, /) -> Any:
        if x is _ARG_UNSET:
            return frozenset()
        return frozenset(_el_iter_for_builtin(x))

    def builtin_complex(real: Any = 0, imag: Any = 0) -> Any:
        if isinstance(real, str):
            return complex(real)
        return complex(real, imag)

    def _complex_impl(interp, args, kwargs):
        if len(args) > 2:
            raise TypeError(f"complex() takes at most 2 arguments ({len(args)} given)")
        kw = dict(kwargs)
        if len(args) > 0:
            real = args[0]
            if 'real' in kw:
                raise TypeError("complex() got multiple values for argument 'real'")
        else:
            real = kw.pop('real', 0)
        if len(args) > 1:
            imag = args[1]
            if 'imag' in kw:
                raise TypeError("complex() got multiple values for argument 'imag'")
        else:
            imag = kw.pop('imag', 0)
        if kw:
            bad = next(iter(kw))
            raise TypeError(f"complex() got an unexpected keyword argument '{bad}'")
        from .interpreter import ELInstance as _CELInst, _MISSING as _CMISSING
        if isinstance(real, _CELInst) and imag == 0:
            # complex(x) dispatches __complex__ first, like real Python -
            # the plain complex(real, imag) builtin_complex had no
            # interpreter reference at all, so it could never dispatch
            # any EL dunder and always fell straight to real Python's
            # complex(), raising on any ELInstance.
            r = interp._try_dunder(real, '__complex__', [])
            if r is not _CMISSING:
                if not isinstance(r, complex):
                    from .interpreter import _display_type_name as _dtn
                    raise TypeError(f"__complex__ returned non-complex (type {_dtn(r)})")
                return r
        return builtin_complex(real, imag)

    def builtin_maketrans(a: Any, b: Any = None, c: Any = None) -> Any:
        if b is None:
            return str.maketrans(a)
        if c is None:
            return str.maketrans(a, b)
        return str.maketrans(a, b, c)

    def builtin_translate(s: Any, table: Any) -> str:
        return str(s).translate(table)

    def _el_index(x: Any) -> int:
        """int(x), but dispatching __index__ (falling back to __int__)
        for a custom int-like ELInstance - bin()/hex()/oct()/range() all
        need this the same way the real int() builtin already does,
        since plain Python int() just raises on an ELInstance (it has
        no native Python __int__/__index__ dunder of its own)."""
        from .interpreter import ELInstance as _ELI, _MISSING as _IDX_MISSING
        if isinstance(x, _ELI):
            interp_ref = getattr(env, '_interp_ref', None)
            if interp_ref is not None:
                r = interp_ref._try_dunder(x, '__index__', [])
                if r is not _IDX_MISSING:
                    return _el_check_intlike_result(r, '__index__')
                r = interp_ref._try_dunder(x, '__int__', [])
                if r is not _IDX_MISSING:
                    return _el_check_intlike_result(r, '__int__')
            raise TypeError(f"'{x.cls.name}' object cannot be interpreted as an integer")
        # Real Python's bin()/hex()/oct()/chr() go through __index__, not
        # int(): a float or numeric string must raise TypeError rather
        # than being silently truncated/parsed (bin(3.5) was '0b11' and
        # bin("3") was also '0b11').
        import operator
        return operator.index(x)

    def builtin_bin(x: Any, /) -> str:
        return bin(_el_index(x))

    def builtin_hex(x: Any, /) -> str:
        return hex(_el_index(x))

    def builtin_oct(x: Any, /) -> str:
        return oct(_el_index(x))

    def builtin_bool(x: Any) -> bool:
        return bool(x)

    def builtin_reversed(x: Any) -> Any:
        # Real Python's reversed() is a lazy iterator - return the
        # real reversed() object (or, when that type doesn't support
        # it directly, a plain Python list.__reversed__-style
        # iterator over a materialized copy) rather than a plain list,
        # the same next()-breaking bug map/filter/zip/enumerate had.
        try:
            return reversed(list(x))
        except Exception:
            try:
                lst = list(x)
                lst.reverse()
                return iter(lst)
            except Exception:
                raise RuntimeError("Object is not reversible")

    def _reversed_impl(interp, args, kwargs):
        # CPython's reversed(sequence, /) takes exactly one positional
        # argument and no keywords; extra positional args and keywords
        # were previously ignored (or IndexError'd on zero args).
        if kwargs:
            raise TypeError("reversed() takes no keyword arguments")
        if not args:
            raise TypeError("reversed() missing 1 required positional argument: 'sequence'")
        if len(args) > 1:
            raise TypeError(f"reversed() takes exactly one argument ({len(args)} given)")
        x = args[0]
        from .interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
        if isinstance(x, _ELInst):
            r = interp._try_dunder(x, '__reversed__', [])
            if r is not _DUNDER_MISSING:
                return r
            iterable = interp._to_iterable(x)
            if iterable is not None:
                return reversed(list(iterable))
        return builtin_reversed(x)

    def builtin_ord(char: Any) -> int:
        # CPython's ord() takes a single-character str OR a length-1
        # bytes/bytearray (returning that byte's value); it never
        # coerces arbitrary objects through str(). Previously str(9)
        # made ord(9) return 57 (ord('9')) instead of raising TypeError,
        # and bytes were stringified to "b'a'" (length 4) and rejected.
        if isinstance(char, str):
            if len(char) != 1:
                raise TypeError(f"ord() expected a character, but string of length {len(char)} found")
            return ord(char)
        if isinstance(char, (bytes, bytearray)):
            if len(char) != 1:
                # Real CPython uses the same "character"/"string" wording
                # for a wrong-length bytes/bytearray as it does for str -
                # it never names "bytes"/"bytearray" here, even though
                # the argument itself was bytes-like.
                raise TypeError(f"ord() expected a character, but string of length {len(char)} found")
            return ord(char)
        from .interpreter import _display_type_name as _dtn
        raise TypeError(f"ord() expected string of length 1, but {_dtn(char)} found")

    def builtin_chr(codepoint: Any) -> str:
        # _el_index() uses the __index__ protocol (including for EL
        # instances), matching CPython: floats and strings are rejected
        # with TypeError instead of being int()-truncated/parsed, so
        # chr(3.0) no longer returns '\x03' and chr("65") no longer
        # returns 'A'.
        cp = _el_index(codepoint)
        if cp < 0 or cp > 0x10FFFF:
            # Real CPython's message (stable across 3.13/3.14):
            # "chr() arg not in range(0x110000)" - not the hand-written
            # "valid Unicode range (0x0 to 0x10FFFF)" wording.
            raise ValueError("chr() arg not in range(0x110000)")
        return chr(cp)

    def _check_bytes_text_args(x: Any, encoding: Any, errors: Any, fname: str) -> None:
        # encoding/errors are only valid together with a str source.
        # Previously bytes(3, "utf-8") silently ignored the encoding
        # (returning b"\x00\x00\x00") and non-str encoding values were
        # str()-coerced; CPython raises TypeError for both, and for a
        # non-str encoding/errors argument.
        from .interpreter import _display_type_name as _dtn
        if encoding is not _ARG_UNSET:
            if not isinstance(encoding, str):
                raise TypeError(
                    f"{fname}() argument 'encoding' must be str, not {_dtn(encoding)}"
                )
            if not isinstance(x, str):
                raise TypeError("encoding without a string argument")
        if errors is not _ARG_UNSET:
            if not isinstance(errors, str):
                raise TypeError(
                    f"{fname}() argument 'errors' must be str, not {_dtn(errors)}"
                )
            if not isinstance(x, str):
                raise TypeError("errors without a string argument")
            if encoding is _ARG_UNSET:
                raise TypeError("string argument without an encoding")
        if isinstance(x, str) and encoding is _ARG_UNSET:
            raise TypeError("string argument without an encoding")

    def builtin_bytes(x: Any = _ARG_UNSET, encoding: Any = _ARG_UNSET,
                      errors: Any = _ARG_UNSET) -> bytes:
        _check_bytes_text_args(x, encoding, errors, "bytes")
        if x is _ARG_UNSET or x is None:
            return b""
        if isinstance(x, str):
            enc = "utf-8" if encoding is _ARG_UNSET else encoding
            err = "strict" if errors is _ARG_UNSET else errors
            return x.encode(enc, err)
        if isinstance(x, int):
            return bytes(x)
        if isinstance(x, (bytes, bytearray)):
            return bytes(x)
        try:
            return bytes(list(_el_iter_for_builtin(x)))
        except ValueError:
            raise
        except Exception as e:
            raise TypeError(f"cannot convert {type(x).__name__} to bytes: {e}")

    def builtin_bytearray(x: Any = _ARG_UNSET, encoding: Any = _ARG_UNSET,
                          errors: Any = _ARG_UNSET) -> bytearray:
        _check_bytes_text_args(x, encoding, errors, "bytearray")
        if x is _ARG_UNSET or x is None:
            return bytearray()
        if isinstance(x, str):
            enc = "utf-8" if encoding is _ARG_UNSET else encoding
            err = "strict" if errors is _ARG_UNSET else errors
            return bytearray(x, enc, err)
        if isinstance(x, int):
            return bytearray(x)
        if isinstance(x, (bytes, bytearray)):
            return bytearray(x)
        try:
            return bytearray(list(_el_iter_for_builtin(x)))
        except ValueError:
            raise
        except Exception as e:
            raise TypeError(f"cannot convert {type(x).__name__} to bytearray: {e}")

    def builtin_bytes_fromhex(s: Any) -> bytes:
        return bytes.fromhex(str(s))

    def builtin_str_encode(s: Any, encoding: Any = "utf-8") -> bytes:
        return str(s).encode(str(encoding))

    def builtin_open(path: Any, mode: Any = "r", encoding: Any = "utf-8") -> ELFile:
        return ELFile(str(path), str(mode), str(encoding))

    def builtin_round(x: Any, ndigits: Any = None) -> Any:
        if ndigits is None:
            return round(x)
        # ndigits must follow the __index__ protocol (int() coercion
        # silently truncated floats and parsed numeric strings, e.g.
        # round(1.234, 2.9) returned 1.23 instead of raising TypeError).
        import operator as _operator
        return round(x, _operator.index(ndigits))

    def _round_impl(interp, args, kwargs):
        if len(args) > 2:
            raise TypeError(f"round() takes at most 2 arguments ({len(args)} given)")
        kw = dict(kwargs)
        if len(args) >= 1:
            x = args[0]
            if 'number' in kw:
                raise TypeError("round() got multiple values for argument 'number'")
        else:
            x = kw.pop('number', _ARG_UNSET)
        if len(args) >= 2:
            ndigits = args[1]
            if 'ndigits' in kw:
                raise TypeError("round() got multiple values for argument 'ndigits'")
        else:
            ndigits = kw.pop('ndigits', None)
        if kw:
            bad = next(iter(kw))
            raise TypeError(f"round() got an unexpected keyword argument '{bad}'")
        if x is _ARG_UNSET:
            raise TypeError("round() missing required argument 'number' (pos 1)")
        from .interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
        if isinstance(x, _ELInst):
            # CPython calls __round__() with no arguments when ndigits is
            # omitted (or explicitly None), and __round__(ndigits) otherwise.
            # Passing a spurious None broke ordinary `def __round__(self):`
            # methods (TypeError: takes 0 positional argument(s) but 1 given).
            round_args = [] if ndigits is None else [ndigits]
            r = interp._try_dunder(x, '__round__', round_args)
            if r is not _DUNDER_MISSING:
                return r
        return builtin_round(x, ndigits)

    def builtin_divmod(a: Any, b: Any):
        # Real Python's own ZeroDivisionError already has the right
        # message - and it differs by operand type ("integer division
        # or modulo by zero" for int, "float divmod()" for float) - a
        # single hardcoded "divmod() integer division or modulo by
        # zero" override was wrong for floats and added a non-existent
        # "divmod() " prefix for ints.
        return divmod(a, b)

    def _divmod_impl(interp, args, kwargs):
        if kwargs:
            raise TypeError("divmod() takes no keyword arguments")
        if len(args) != 2:
            raise TypeError(f"divmod expected 2 arguments, got {len(args)}")
        a, b = args[0], args[1]
        from .interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
        if isinstance(a, _ELInst):
            r = interp._try_dunder(a, '__divmod__', [b])
            if r is not _DUNDER_MISSING and r is not NotImplemented:
                return r
        if isinstance(b, _ELInst):
            r = interp._try_dunder(b, '__rdivmod__', [a])
            if r is not _DUNDER_MISSING and r is not NotImplemented:
                return r
        return builtin_divmod(a, b)

    def builtin_pow(base: Any, exp: Any, mod: Any = None) -> Any:
        if mod is None:
            return base ** exp
        # Three-argument pow() requires all arguments to be integers
        # (__index__ / int subclasses). The old int() coercion silently
        # accepted floats and numeric strings and truncated them, e.g.
        # pow(2, 3, 2.5) returned 0 instead of raising TypeError.
        return pow(base, exp, mod)

    def _check_format_spec(spec: Any) -> str:
        # CPython requires format_spec to be a str: format(5, 3),
        # format(5, 3.5) and format(5, None) all raise TypeError instead
        # of str()-coercing the spec ("3" padded the number to "  5",
        # "None" raised ValueError, an int-like EL instance could supply
        # its own spec via __str__).
        if not isinstance(spec, str):
            from .interpreter import _display_type_name as _dtn
            raise TypeError(f"format() argument 2 must be str, not {_dtn(spec)}")
        return spec

    def builtin_format(value: Any, spec: Any = "") -> str:
        # Real Python's format() raises whichever of ValueError/TypeError
        # the underlying __format__ raises (e.g. TypeError for an
        # ELInstance with no __format__ override, ValueError for an
        # unknown format code) - this previously always coerced both to
        # a ValueError with different wording, so `except TypeError:`
        # could never catch the TypeError case.
        return format(value, _check_format_spec(spec))

    def _format_impl(interp, args, kwargs):
        if kwargs:
            bad = next(iter(kwargs))
            raise TypeError(f"format() got an unexpected keyword argument '{bad}'")
        if not args:
            raise TypeError("format() missing required argument 'value' (pos 1)")
        if len(args) > 2:
            raise TypeError(f"format expected at most 2 arguments, got {len(args)}")
        value = args[0]
        spec = _check_format_spec(args[1] if len(args) > 1 else "")
        from .interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
        if isinstance(value, _ELInst):
            r = interp._try_dunder(value, '__format__', [spec])
            if r is not _DUNDER_MISSING:
                if not isinstance(r, str):
                    from .interpreter import _display_type_name as _dtn
                    raise TypeError(f"__format__ must return a str, not {_dtn(r)}")
                return r
        return builtin_format(value, spec)

    def builtin_hash(value: Any) -> int:
        # ELInstance.__hash__ already dispatches the __hash__ dunder (or
        # falls back to id()-based identity hashing) via its own _interp
        # reference, so Python's hash() just works here directly.
        try:
            return hash(value)
        except TypeError as e:
            raise TypeError(str(e))

    # Higher-level utilities
    def _call1(interp, fn, arg):
        try:
            # Late import to avoid cycles
            from .interpreter import Function as _ELF, BuiltinFunction as _EBF, ELClass as _ELC, ELInstance as _ELI, _MISSING as _CALL1_MISSING
            from .ffi import PythonFunction as _PYF, PythonMethod as _PYM
        except Exception:
            _ELF = _EBF = _ELC = _ELI = _PYF = _PYM = None  # type: ignore
            _CALL1_MISSING = object()
        if _ELF is not None and isinstance(fn, _ELF):
            return fn(interp, [arg])
        if _EBF is not None and isinstance(fn, _EBF):
            return fn(interp, [arg])
        if _ELC is not None and isinstance(fn, _ELC):
            return fn(interp, [arg])
        if _ELI is not None and isinstance(fn, _ELI):
            # A plain ELInstance whose class implements __call__ (e.g. a
            # class-based predicate/functor), dispatched the same way a
            # direct EL call expression would.
            r = interp._try_dunder(fn, '__call__', [arg])
            if r is not _CALL1_MISSING:
                return r
            raise TypeError(f"'{fn.cls.name}' object is not callable")
        if _PYF is not None and isinstance(fn, (_PYF, _PYM)):
            return fn(interp, [arg])
        if callable(fn):
            return fn(arg)
        from .interpreter import _display_type_name as _dtn
        raise TypeError(f"'{_dtn(fn)}' object is not callable")

    def _call_many(interp, fn, args):
        args = list(args)
        if len(args) == 1:
            return _call1(interp, fn, args[0])
        if len(args) == 2:
            return _call2(interp, fn, args[0], args[1])
        try:
            from .interpreter import Function as _ELF, BuiltinFunction as _EBF, ELClass as _ELC, ELInstance as _ELI, _MISSING as _CALLN_MISSING
            from .ffi import PythonFunction as _PYF, PythonMethod as _PYM
        except Exception:
            _ELF = _EBF = _ELC = _ELI = _PYF = _PYM = None  # type: ignore
            _CALLN_MISSING = object()
        if _ELF is not None and isinstance(fn, (_ELF, _EBF, _ELC, _PYF, _PYM)):
            return fn(interp, args)
        if _ELI is not None and isinstance(fn, _ELI):
            r = interp._try_dunder(fn, '__call__', args)
            if r is not _CALLN_MISSING:
                return r
            raise TypeError(f"'{fn.cls.name}' object is not callable")
        if callable(fn):
            return fn(*args)
        from .interpreter import _display_type_name as _dtn
        raise TypeError(f"'{_dtn(fn)}' object is not callable")

    def el_sorted(interp, seq: Any, key=None, reverse: Any = False):
        lst = list(interp._to_iterable(seq))
        if key is None:
            try:
                return sorted(lst, reverse=bool(reverse))
            except TypeError:
                from .interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
                if any(isinstance(x, _ELInst) for x in lst):
                    import functools as _functools

                    def _cmp(a, b):
                        if isinstance(a, _ELInst):
                            lt = interp._try_dunder(a, '__lt__', [b])
                            if lt is not _DUNDER_MISSING:
                                return -1 if lt else (1 if interp._try_dunder(b, '__lt__', [a]) is True else 0)
                        if isinstance(b, _ELInst):
                            gt = interp._try_dunder(b, '__lt__', [a])
                            if gt is not _DUNDER_MISSING:
                                return 1 if gt else -1
                        return -1 if a < b else (1 if a > b else 0)

                    return sorted(lst, key=_functools.cmp_to_key(_cmp), reverse=bool(reverse))
                raise
        # Python's sorted() is guaranteed stable - items that compare
        # equal under `key` keep their original relative order. This
        # previously broke that guarantee by tacking the raw item on as
        # a secondary sort key (to "break ties"), which actively
        # reorders ties among otherwise-comparable items instead of
        # preserving input order, and needed its own except-fallback
        # for items that aren't comparable. Using only the key - which
        # is all Python's own sort ever needs - avoids both problems.
        key_func = cast(Any, (lambda x: _call1(interp, key, x)))
        return sorted(lst, key=key_func, reverse=bool(reverse))

    def el_map(interp, fn, seq: Any, *more):
        # Real Python's map() is a lazy iterator - it advances its
        # source(s) one at a time, from next(mapped) calls, rather than
        # consuming everything up front. Returning a plain list instead
        # broke next(mapped) entirely ("'list' object is not an
        # iterator") and over-consumed any iterator shared with the
        # caller. A plain Python generator gets real suspend/resume for
        # free - no EL-level yield/threading machinery needed, since
        # the loop body here is plain Python, not user EL code.
        iterables = [interp._to_iterable(seq)] + [interp._to_iterable(s) for s in more]
        if len(iterables) == 1:
            for x in iterables[0]:
                yield _call1(interp, fn, x)
        else:
            for args in zip(*iterables):
                yield _call_many(interp, fn, args)

    def el_filter(interp, fn, seq: Any):
        # Same laziness reasoning as el_map above.
        if fn is None:
            for x in interp._to_iterable(seq):
                if interp.truthy(x):
                    yield x
        else:
            for x in interp._to_iterable(seq):
                if interp.truthy(_call1(interp, fn, x)):
                    yield x

    # any/all
    def builtin_any(seq: Any) -> bool:
        return any(bool(x) for x in seq)

    def builtin_all(seq: Any) -> bool:
        return all(bool(x) for x in seq)

    def _any_impl(interp, args, kwargs):
        if kwargs:
            raise TypeError("any() takes no keyword arguments")
        if len(args) != 1:
            raise TypeError(f"any() takes exactly one argument ({len(args)} given)")
        return any(interp.truthy(x) for x in interp._to_iterable(args[0]))

    def _all_impl(interp, args, kwargs):
        if kwargs:
            raise TypeError("all() takes no keyword arguments")
        if len(args) != 1:
            raise TypeError(f"all() takes exactly one argument ({len(args)} given)")
        return all(interp.truthy(x) for x in interp._to_iterable(args[0]))

    # reduce: reduce(fn, seq[, initial])
    def _call2(interp, fn, a, b):
        try:
            from .interpreter import Function as _ELF, BuiltinFunction as _EBF, ELClass as _ELC, ELInstance as _ELI, _MISSING as _CALL2_MISSING
            from .ffi import PythonFunction as _PYF, PythonMethod as _PYM
        except Exception:
            _ELF = _EBF = _ELC = _ELI = _PYF = _PYM = None  # type: ignore
            _CALL2_MISSING = object()
        if _ELF is not None and isinstance(fn, _ELF):
            return fn(interp, [a, b])
        if _EBF is not None and isinstance(fn, _EBF):
            return fn(interp, [a, b])
        if _ELC is not None and isinstance(fn, _ELC):
            return fn(interp, [a, b])
        if _ELI is not None and isinstance(fn, _ELI):
            r = interp._try_dunder(fn, '__call__', [a, b])
            if r is not _CALL2_MISSING:
                return r
            raise TypeError(f"'{fn.cls.name}' object is not callable")
        if _PYF is not None and isinstance(fn, (_PYF, _PYM)):
            return fn(interp, [a, b])
        if callable(fn):
            return fn(a, b)
        from .interpreter import _display_type_name as _dtn
        raise TypeError(f"'{_dtn(fn)}' object is not callable")

    def el_reduce(interp, fn, seq: Any, *rest: Any):
        it = iter(interp._to_iterable(seq))
        if rest:
            acc = rest[0]
        else:
            try:
                acc = next(it)
            except StopIteration:
                raise TypeError("reduce() of empty iterable with no initial value")
        for x in it:
            acc = _call2(interp, fn, acc, x)
        return acc

    # String predicates
    def startswith(s: Any, prefix: Any) -> bool:
        return str(s).startswith(str(prefix))

    def endswith(s: Any, suffix: Any) -> bool:
        return str(s).endswith(str(suffix))

    # File I/O (simple)
    def read_text(path: Any, encoding: Any = 'utf-8') -> str:
        with open(str(path), 'r', encoding=str(encoding)) as f:
            return f.read()

    def write_text(path: Any, data: Any, encoding: Any = 'utf-8') -> None:
        with open(str(path), 'w', encoding=str(encoding)) as f:
            f.write(str(data))

    # JSON helpers
    def json_loads(s: Any) -> Any:
        return json.loads(str(s))

    def json_dumps(obj: Any) -> str:
        return json.dumps(obj)

    def read_json(path: Any, encoding: Any = 'utf-8') -> Any:
        with open(str(path), 'r', encoding=str(encoding)) as f:
            return json.load(f)

    def write_json(path: Any, obj: Any, encoding: Any = 'utf-8') -> None:
        with open(str(path), 'w', encoding=str(encoding)) as f:
            json.dump(obj, f)

    # Time helpers
    def sleep(seconds: Any) -> None:
        time.sleep(float(seconds))

    def time_now() -> float:
        return time.time()

    # OS helpers
    def getenv(name: Any, default: Any = None) -> Any:
        return os.getenv(str(name), default)

    def os_sep() -> str:
        r"""Return the OS path separator (\ on Windows, / on Unix)."""
        return os.sep

    def os_getcwd() -> str:
        """Return the current working directory, for pathlib.el's
        resolve()/absolute() to join a relative path against without
        needing to import the (FFI) os module itself."""
        return os.getcwd()

    # File system helpers
    def file_exists(path: Any) -> bool:
        """Check if a file or directory exists."""
        from pathlib import Path
        return Path(str(path)).exists()

    def file_size(path: Any) -> int:
        """Get the size of a file in bytes."""
        from pathlib import Path
        return Path(str(path)).stat().st_size

    def is_file(path: Any) -> bool:
        """Check if path is a file."""
        from pathlib import Path
        return Path(str(path)).is_file()

    def is_dir(path: Any) -> bool:
        """Check if path is a directory."""
        from pathlib import Path
        return Path(str(path)).is_dir()

    def list_dir(path: Any = ".") -> list:
        """List contents of a directory."""
        from pathlib import Path
        return [str(p.name) for p in Path(str(path)).iterdir()]

    def mkdir(path: Any, parents: bool = False, exist_ok: bool = False) -> None:
        """Create a directory."""
        from pathlib import Path
        Path(str(path)).mkdir(parents=parents, exist_ok=exist_ok)

    def remove_file(path: Any) -> None:
        """Remove a file."""
        from pathlib import Path
        Path(str(path)).unlink()

    if _BuiltinFunction is not None:
        env.define("print", _BuiltinFunction('print', _print_impl))
    else:
        env.define("print", builtin_print)

    def _push_stdout_redirect(interp, args, kwargs):
        """Internal helper backing contextlib.redirect_stdout: push a
        new default print() target for the duration of the `with`
        block."""
        target = args[0]
        stack = getattr(interp, '_stdout_redirect_stack', None)
        if stack is None:
            stack = []
            interp._stdout_redirect_stack = stack
        stack.append(target)

    def _pop_stdout_redirect(interp, args, kwargs):
        stack = getattr(interp, '_stdout_redirect_stack', None)
        if stack:
            stack.pop()

    def _push_stderr_redirect(interp, args, kwargs):
        """Internal helper backing contextlib.redirect_stderr: push a
        new default stderr-write target for the duration of the `with`
        block (consulted by warnings.warn(), which is pure-EL code's
        own common path for writing to stderr)."""
        target = args[0]
        stack = getattr(interp, '_stderr_redirect_stack', None)
        if stack is None:
            stack = []
            interp._stderr_redirect_stack = stack
        stack.append(target)

    def _pop_stderr_redirect(interp, args, kwargs):
        stack = getattr(interp, '_stderr_redirect_stack', None)
        if stack:
            stack.pop()

    def _current_stderr_redirect(interp, args, kwargs):
        stack = getattr(interp, '_stderr_redirect_stack', None)
        return stack[-1] if stack else None

    if _BuiltinFunction is not None:
        env.define("__push_stdout_redirect__", _BuiltinFunction('__push_stdout_redirect__', _push_stdout_redirect))
        env.define("__pop_stdout_redirect__", _BuiltinFunction('__pop_stdout_redirect__', _pop_stdout_redirect))
        env.define("__push_stderr_redirect__", _BuiltinFunction('__push_stderr_redirect__', _push_stderr_redirect))
        env.define("__pop_stderr_redirect__", _BuiltinFunction('__pop_stderr_redirect__', _pop_stderr_redirect))
        env.define("__current_stderr_redirect__", _BuiltinFunction('__current_stderr_redirect__', _current_stderr_redirect))
    env.define("len", builtin_len)
    env.define("NotImplemented", NotImplemented)
    env.define("Ellipsis", Ellipsis)

    def _require_attr_name(name):
        # CPython requires attribute names to be a str. The old str()
        # coercion in getattr()/setattr()/delattr()/hasattr() silently
        # turned e.g. getattr(obj, 123) into a lookup of attribute "123"
        # (and hasattr(obj, 123) into False) instead of raising TypeError,
        # and an EL instance with __str__ could smuggle its stringified
        # value in as the attribute name.
        if not isinstance(name, str):
            from .interpreter import _display_type_name as _dtn
            raise TypeError(f"attribute name must be string, not '{_dtn(name)}'")
        return name

    def _object_setattr(instance, name, value):
        # Bypasses any __setattr__ override, same as Python's
        # object.__setattr__(self, name, value) escape hatch - but, like
        # real Python's default object.__setattr__, still runs the
        # property-setter / data-descriptor __set__ protocol before
        # falling back to storing in the instance dict.
        _require_attr_name(name)
        from .interpreter import ELInstance as _OSI
        if isinstance(instance, _OSI):
            interp = getattr(instance, '_interp', None)
            if interp is not None:
                interp._default_set_attr(instance, name, value)
            else:
                if instance.fields is None:
                    instance.fields = {}
                instance.fields[name] = value
        else:
            setattr(instance, name, value)

    def _object_getattribute(instance, name):
        # Real Python's object.__getattribute__ runs the *full* default
        # attribute lookup (instance fields, then the class's own
        # methods/properties/descriptors via its MRO) - previously this
        # only ever checked instance fields, so calling
        # `object.__getattribute__(self, name)` from inside a custom
        # __getattribute__() override (the standard way to fall back to
        # default behavior) raised AttributeError for anything that
        # wasn't a plain instance attribute, e.g. a method defined on
        # the class.
        _require_attr_name(name)
        from .interpreter import ELInstance as _OSI
        if isinstance(instance, _OSI):
            attr_value = instance.get_attr(name)
            # get_attr() is lazy for properties - it only resolves which
            # descriptor applies, returning a _PropertyAccessor marker
            # rather than invoking the getter (invocation normally
            # happens at the `obj.attr` access site, which this bypasses
            # entirely) - without this, object.__getattribute__ returned
            # the raw marker object itself instead of the property's
            # actual value.
            interp = getattr(instance, '_interp', None)
            if interp is not None:
                attr_value = interp._resolve_property_accessor(attr_value, name)
            return attr_value
        return getattr(instance, name)

    def _object_delattr(instance, name):
        # Like object.__setattr__ above, bypasses any custom __delattr__
        # override but still runs the default property-deleter /
        # descriptor __delete__ protocol before removing a plain field.
        _require_attr_name(name)
        from .interpreter import ELInstance as _OSI
        if isinstance(instance, _OSI):
            interp = getattr(instance, '_interp', None)
            if interp is not None:
                interp._default_del_attr(instance, name)
            else:
                fields = instance.fields if instance.fields is not None else {}
                if name not in fields:
                    raise AttributeError(name)
                del fields[name]
        else:
            delattr(instance, name)

    def _object_new(cls, *extra_args):
        from .interpreter import ELInstance as _OSI
        inst = _OSI(cls)
        return inst

    _object_base_dict = _ObjectBaseDict({
        "__setattr__": _object_setattr,
        "__getattribute__": _object_getattribute,
        "__delattr__": _object_delattr,
        "__new__": _object_new,
        # Lets the interpreter's call dispatch recognize `object()`
        # itself (not just `class Foo(object):`) and construct a real
        # Python object() sentinel instead of raising "Attempted to
        # call non-function" (a dict, which EL's `object` otherwise
        # is, was never callable at all before this).
        "__is_object_base__": True,
    })
    env.define("object", _object_base_dict)
    global _OBJECT_BASE_SENTINEL
    _OBJECT_BASE_SENTINEL = _object_base_dict
    env.define("range", builtin_range)

    def builtin_slice(*args: Any) -> slice:
        if len(args) == 1:
            return slice(args[0])
        if len(args) == 2:
            return slice(args[0], args[1])
        if len(args) == 3:
            return slice(args[0], args[1], args[2])
        if len(args) == 0:
            raise TypeError("slice expected at least 1 argument, got 0")
        raise TypeError(f"slice expected at most 3 arguments, got {len(args)}")
    builtin_slice._python_type = slice  # type: ignore[attr-defined]
    env.define("slice", builtin_slice)
    env.define("int", int)
    env.define("float", float)
    env.define("str", str)
    env.define("input", builtin_input)
    env.define("math_pi", math.pi)
    if _BuiltinFunction is not None:
        env.define("sum", _BuiltinFunction('sum', _sum_impl))
    else:
        env.define("sum", builtin_sum)
    if _BuiltinFunction is not None:
        env.define("min", _BuiltinFunction('min', _make_minmax_impl(min)))
        env.define("max", _BuiltinFunction('max', _make_minmax_impl(max)))
    else:
        env.define("min", builtin_min)
        env.define("max", builtin_max)
    env.define("append", builtin_append)
    env.define("pop", builtin_pop)
    env.define("join", builtin_join)
    env.define("split", builtin_split)
    env.define("replace", builtin_replace)
    env.define("strip", builtin_strip)
    env.define("lstrip", builtin_lstrip)
    env.define("rstrip", builtin_rstrip)
    env.define("find", builtin_find)
    env.define("count", builtin_count)
    env.define("upper", builtin_upper)
    env.define("lower", builtin_lower)
    env.define("title", builtin_title)
    env.define("splitlines", builtin_splitlines)
    env.define("isdigit", builtin_isdigit)
    env.define("isalpha", builtin_isalpha)
    env.define("isspace", builtin_isspace)
    env.define("keys", dict_keys)
    env.define("values", dict_values)
    env.define("items", dict_items)
    env.define("get", dict_get)
    env.define("setdefault", dict_setdefault)
    env.define("update", dict_update)
    env.define("union", set_union)
    env.define("intersection", set_intersection)
    env.define("difference", set_difference)
    if _BuiltinFunction is not None:
        env.define("abs", _BuiltinFunction('abs', _abs_impl))
    else:
        env.define("abs", builtin_abs)
    env.define("enumerate", builtin_enumerate)
    env.define("zip", builtin_zip)
    env.define("type", builtin_type)
    builtin_set._python_type = set  # type: ignore[attr-defined]
    env.define("set", builtin_set)
    builtin_frozenset._python_type = frozenset  # type: ignore[attr-defined]
    env.define("frozenset", builtin_frozenset)
    _complex_bf = _BuiltinFunction('complex', _complex_impl)
    _complex_bf._python_type = complex  # type: ignore[attr-defined]
    env.define("complex", _complex_bf)
    env.define("maketrans", builtin_maketrans)
    env.define("translate", builtin_translate)
    env.define("bin", builtin_bin)
    env.define("hex", builtin_hex)
    env.define("oct", builtin_oct)
    builtin_list._python_type = list  # type: ignore[attr-defined]
    env.define("list", builtin_list)
    builtin_tuple._python_type = tuple  # type: ignore[attr-defined]
    env.define("tuple", builtin_tuple)
    env.define("bool", bool)
    if _BuiltinFunction is not None:
        env.define("reversed", _BuiltinFunction('reversed', _reversed_impl))
    else:
        env.define("reversed", builtin_reversed)
    env.define("any", builtin_any)
    env.define("all", builtin_all)
    # Utilities registered as real builtins to have access to Interpreter
    if _BuiltinFunction is not None:
        def _sorted_impl(interp, args, kwargs):
            # CPython: sorted(iterable, /, *, key=None, reverse=False).
            # The iterable is positional-only, key/reverse are
            # keyword-only, and unknown keywords raise TypeError instead
            # of being silently ignored.
            unexpected = [k for k in kwargs if k not in ('key', 'reverse')]
            if unexpected:
                # Real CPython's sorted() delegates its keyword-argument
                # validation to list.sort() internally, so the message
                # says "sort()", not "sorted()" (verified stable across
                # Python 3.13 and 3.14 - a quirk of CPython's own
                # implementation, not a version difference).
                raise TypeError(f"sort() got an unexpected keyword argument '{unexpected[0]}'")
            if not args:
                raise TypeError("sorted() missing 1 required positional argument: 'iterable'")
            if len(args) > 1:
                raise TypeError(f"sorted() takes 1 positional argument but {len(args)} were given")
            seq = args[0]
            key = kwargs.get('key', None)
            reverse = kwargs.get('reverse', False)
            return el_sorted(interp, seq, key, reverse)

        def _map_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'map')
            if len(args) < 2:
                raise TypeError("map() must have at least two arguments")
            fn = args[0]
            return el_map(interp, fn, *args[1:])

        def _filter_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'filter')
            if len(args) != 2:
                raise TypeError(f"filter expected 2 arguments, got {len(args)}")
            fn, seq = args[0], args[1]
            return el_filter(interp, fn, seq)

        env.define("sorted", _BuiltinFunction('sorted', _sorted_impl))
        env.define("map", _BuiltinFunction('map', _map_impl))
        env.define("filter", _BuiltinFunction('filter', _filter_impl))
        env.define("any", _BuiltinFunction('any', _any_impl))
        env.define("all", _BuiltinFunction('all', _all_impl))
        def _reduce_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'reduce')
            if len(args) < 2:
                raise TypeError(f"reduce() takes at least 2 positional arguments ({len(args)} given)")
            if len(args) > 3:
                raise TypeError(f"reduce() takes at most 3 arguments ({len(args)} given)")
            fn, seq = args[0], args[1]
            if len(args) > 2:
                return el_reduce(interp, fn, seq, args[2])
            return el_reduce(interp, fn, seq)
        env.define("reduce", _BuiltinFunction('reduce', _reduce_impl))

        def _dict_pair_items(interp, arg):
            from .interpreter import ELInstance as _DictELInst, _value_error as _dict_value_error
            for index, item in enumerate(interp._to_iterable(arg)):
                if isinstance(item, _DictELInst):
                    item = list(interp._to_iterable(item))
                if len(item) != 2:
                    raise _dict_value_error(
                        f"dictionary update sequence element #{index} has length {len(item)}; 2 is required"
                    )
                yield item[0], item[1]

        import collections.abc as _collections_abc

        def _dict_impl(interp, args, kwargs):
            if len(args) > 1:
                raise TypeError(
                    f"dict expected at most 1 argument, got {len(args)}"
                )
            if not args:
                result = {}
            else:
                arg = args[0]
                if isinstance(arg, dict):
                    result = dict(arg)
                else:
                    from .ffi import PythonObject as _DictPyObj
                    from .interpreter import ELInstance as _DictELInst2, _MISSING as _DictMissing
                    # A mapping - a PythonObject-wrapped
                    # defaultdict/OrderedDict (not plain `dict` by exact
                    # type, so python_to_el wraps them), or an EL class
                    # implementing the mapping protocol (e.g. EL's own
                    # pure-stdlib Counter/defaultdict/OrderedDict) - is a
                    # *mapping*, not an iterable of pairs: iterating it
                    # natively/via __iter__ yields only its keys, which
                    # would be wrongly unpacked as (k, v) pairs below.
                    underlying = arg.py_obj if isinstance(arg, _DictPyObj) else arg
                    if isinstance(underlying, dict):
                        result = dict(underlying)
                    elif isinstance(underlying, _collections_abc.Mapping):
                        # Any other real Python mapping (ChainMap,
                        # MappingProxyType, OrderedDict/Counter's
                        # underlying dict-like, ...) - not a `dict`
                        # subclass necessarily, but still a genuine
                        # mapping, not an iterable of (k, v) pairs.
                        result = dict(underlying)
                    elif isinstance(arg, _DictELInst2):
                        items_method = interp._try_dunder(arg, 'items', [])
                        if items_method is not _DictMissing:
                            result = {k: v for k, v in items_method}
                        else:
                            result = {k: v for k, v in _dict_pair_items(interp, arg)}
                    elif hasattr(underlying, 'keys') and callable(getattr(underlying, 'keys')):
                        # Python's dict(obj) mapping protocol: an object
                        # with a keys() method (e.g. sqlite3.Row, whose
                        # iteration yields values not (k, v) pairs) is
                        # converted via {k: obj[k] for k in obj.keys()} -
                        # previously falling straight to the pair-unpacking
                        # path made dict(sqlite3_row) raise "'int' object
                        # is not subscriptable".
                        result = {}
                        for k in underlying.keys():
                            result[k] = underlying[k]
                    else:
                        result = {k: v for k, v in _dict_pair_items(interp, arg)}
            result.update(kwargs)
            return result

        def _dict_fromkeys_impl(interp, args, kwargs):
            if not args:
                raise RuntimeError("fromkeys() expects at least 1 argument")
            iterable = args[0]
            value = args[1] if len(args) > 1 else kwargs.get('value')
            return {k: value for k in interp._to_iterable(iterable)}

        _dict_bf = _BuiltinFunction('dict', _dict_impl)
        _dict_bf._python_type = dict  # type: ignore[attr-defined]
        setattr(_dict_bf, 'fromkeys', _BuiltinFunction('fromkeys', _dict_fromkeys_impl))
        env.define("dict", _dict_bf)

        from .interpreter import ELInstance as _ELInstance, ELClass as _ELClass, RuntimeErrorEL as _RTE, UserExceptionEL as _UExc, _type_error as _type_err, _attribute_error as _attr_err

        def _el_get_attr(obj, name, interp=None):
            if isinstance(obj, _ELInstance):
                if interp is not None and not (name.startswith('__') and name.endswith('__')):
                    # Dispatch an EL-level __getattribute__, mirroring
                    # normal `obj.attr` access (the builtins previously
                    # skipped it entirely).
                    from .interpreter import _MISSING as _INTERP_MISSING_GA, _is_attribute_error as _IS_AE
                    try:
                        ga = interp._try_dunder(obj, '__getattribute__', [name])
                    except (_RTE, AttributeError) as e:
                        if not _IS_AE(e):
                            raise
                        from .interpreter import _MISSING as _INTERP_MISSING
                        r = interp._try_dunder(obj, '__getattr__', [name])
                        if r is not _INTERP_MISSING:
                            return r
                        raise AttributeError(name)
                    if ga is not _INTERP_MISSING_GA:
                        return ga
                try:
                    attr_value = obj.get_attr(name)
                    if interp is not None:
                        # obj.get_attr() is lazy for properties - it only
                        # resolves which descriptor applies, returning a
                        # _PropertyAccessor marker rather than invoking
                        # the getter. Without this, hasattr()/getattr()
                        # returned that raw marker object itself (never
                        # actually computing the property), so a getter
                        # that raises never surfaced through them at all.
                        attr_value = interp._resolve_property_accessor(attr_value, name)
                    return attr_value
                except (_RTE, AttributeError) as e:
                    from .interpreter import _is_attribute_error as _IS_AE2
                    if not _IS_AE2(e):
                        raise
                    # Dispatch an EL-level __getattr__ fallback, matching
                    # normal attribute-access dispatch (previously
                    # getattr()/hasattr() bypassed __getattr__ entirely).
                    if interp is not None:
                        from .interpreter import _MISSING as _INTERP_MISSING
                        r = interp._try_dunder(obj, '__getattr__', [name])
                        if r is not _INTERP_MISSING:
                            return r
                    raise AttributeError(name)
            if isinstance(obj, _ELClass):
                try:
                    return obj.get_attr(name)
                except _RTE:
                    raise AttributeError(name)
            if isinstance(obj, dict) and name in obj:
                return obj[name]
            from .ffi import PythonObject as _PyObjGA
            if isinstance(obj, _PyObjGA):
                # A PythonObject wraps a live Python object; its
                # attributes aren't visible to plain getattr() (they go
                # through .get_attr()), so hasattr()/getattr() on a
                # wrapped object (e.g. a sqlite3.Row's .keys, which works
                # fine as `row.keys` in normal attribute access) always
                # returned False / raised.
                try:
                    return obj.get_attr(name)
                except AttributeError:
                    raise AttributeError(name)
            if name == '__code__':
                from .interpreter import Function as _CGF, AsyncFunction as _CGAF, GeneratorFunction as _CGGF, AsyncGeneratorFunction as _CGAGF, _code_proxy_for
                if isinstance(obj, (_CGF, _CGAF, _CGGF, _CGAGF)):
                    return _code_proxy_for(obj)
            return getattr(obj, name)

        def _el_set_attr(obj, name, value, interp=None):
            if isinstance(obj, _ELInstance):
                if interp is not None:
                    # ELInstance.set_attr() doesn't know about EL's own
                    # property-setter protocol at all (that logic lives
                    # separately, in the interpreter's own attribute-
                    # assignment handling, for normal `obj.attr = value`
                    # syntax) - setattr(obj, name, value) previously
                    # always went straight into the instance's own
                    # fields dict, completely bypassing any property
                    # setter instead of invoking it.
                    interp._assign_attr(obj, name, value)
                else:
                    obj.set_attr(name, value)
            elif isinstance(obj, _ELClass):
                obj.attrs[name] = value
            elif hasattr(obj, '__dict__'):
                setattr(obj, name, value)
            else:
                raise _attr_err(
                    f"'{type(obj).__name__}' object has no attribute '{name}' "
                    "and no __dict__ for setting new attributes"
                )

        from .interpreter import _MISSING as _INTERP_MISSING_DEL

        def _el_del_attr(obj, name, interp=None):
            if isinstance(obj, _ELInstance):
                if interp is not None:
                    # Delegates to the same logic as `del obj.attr`
                    # (property deleter / generic __delete__ descriptor /
                    # __delattr__ override / plain field) - delattr()
                    # previously skipped all of that, only ever checking
                    # __delattr__ then falling straight to deleting the
                    # raw field, bypassing any property deleter entirely
                    # (and raising "Attribute not found" for a
                    # property-only attribute with no same-named field).
                    interp._del_attr(obj, name)
                    return
                fields = obj.fields if obj.fields is not None else {}
                if name not in fields:
                    raise _attr_err(f"'{obj.cls.name}' object has no attribute '{name}'")
                del fields[name]
            elif isinstance(obj, _ELClass):
                if name not in obj.attrs:
                    raise _attr_err(f"type object '{obj.name}' has no attribute '{name}'")
                del obj.attrs[name]
            elif hasattr(obj, name):
                delattr(obj, name)
            else:
                raise _attr_err(f"'{type(obj).__name__}' object has no attribute '{name}'")

        def _hasattr_impl(interp, args, kwargs):
            if kwargs:
                raise TypeError("hasattr() takes no keyword arguments")
            if len(args) != 2:
                raise TypeError(f"hasattr expected 2 arguments, got {len(args)}")
            obj, name = args[0], _require_attr_name(args[1])
            try:
                _el_get_attr(obj, name, interp)
                return True
            except (AttributeError, KeyError, _RTE):
                return False

        def _getattr_impl(interp, args, kwargs):
            if kwargs:
                raise TypeError("getattr() takes no keyword arguments")
            if len(args) < 2 or len(args) > 3:
                raise TypeError(f"getattr expected 2 or 3 arguments, got {len(args)}")
            obj, name = args[0], _require_attr_name(args[1])
            default = args[2] if len(args) > 2 else _MISSING
            try:
                return _el_get_attr(obj, name, interp)
            except (AttributeError, KeyError, _RTE):
                if default is _MISSING:
                    raise AttributeError(f"Attribute '{name}' not found")
                return default

        def _setattr_impl(interp, args, kwargs):
            if kwargs:
                raise TypeError("setattr() takes no keyword arguments")
            if len(args) != 3:
                raise TypeError(f"setattr expected 3 arguments, got {len(args)}")
            obj, name, value = args[0], _require_attr_name(args[1]), args[2]
            _el_set_attr(obj, name, value, interp)

        def _delattr_impl(interp, args, kwargs):
            if kwargs:
                raise TypeError("delattr() takes no keyword arguments")
            if len(args) != 2:
                raise TypeError(f"delattr expected 2 arguments, got {len(args)}")
            obj, name = args[0], _require_attr_name(args[1])
            _el_del_attr(obj, name, interp)

        env.define("hasattr", _BuiltinFunction('hasattr', _hasattr_impl))
        env.define("getattr", _BuiltinFunction('getattr', _getattr_impl))
        env.define("setattr", _BuiltinFunction('setattr', _setattr_impl))
        env.define("delattr", _BuiltinFunction('delattr', _delattr_impl))

        from .interpreter import Function as _ELFunction, AsyncFunction as _ELAsync

        def _el_is_callable(obj):
            if isinstance(obj, (_ELFunction, _ELAsync, _BuiltinFunction, _ELClass)):
                return True
            # EL's global `object` is a plain dict (not an ELClass), but
            # `object()` is a real, callable constructor (see the
            # matching Call-dispatch case in the interpreter).
            if isinstance(obj, dict) and obj.get('__is_object_base__'):
                return True
            if isinstance(obj, _ELInstance):
                try:
                    obj.get_attr('__call__', _type_only=True)
                    return True
                except _RTE:
                    return False
            return callable(obj)

        def _unwrap_type(cls):
            """Unwrap a builtin (BuiltinFunction or plain function) that
            wraps a Python type (e.g. str, tuple, list, set) so
            isinstance()/issubclass() see the real type, not the wrapper."""
            if hasattr(cls, '_python_type'):
                python_type = cls._python_type
                # When cls is itself a PythonFunction wrapper (e.g.
                # el/stdlib/datetime.py's date/el/stdlib/ipaddress.py's
                # IPv4Address, bare functions tagged with _python_type),
                # `cls._python_type` goes through PythonFunction.__getattr__,
                # which re-wraps the real type in another PythonFunction
                # (since a type is callable) instead of returning it raw -
                # unwrap that one extra level, mirroring the identical fix
                # in the interpreter's builtin-type attribute-access path.
                from .ffi import PythonFunction as _PyFuncForType
                if isinstance(python_type, _PyFuncForType):
                    python_type = python_type.py_func
                # A _python_type tag is only useful if it's an actual
                # type - some real stdlib "classes" (e.g. threading.Lock
                # before Python 3.13) are plain factory functions on
                # older Python versions, not real types, so tagging them
                # can't make isinstance() work there either. Falling
                # back to `cls` keeps behavior identical to having no
                # tag at all in that case, rather than feeding a
                # non-type into the isinstance(cls, type) check below.
                if isinstance(python_type, type):
                    return python_type
            return cls

        def _call_subclasshook(interp, parent, candidate):
            """If `parent` (or a class in its MRO) defines
            __subclasshook__, call it as a classmethod with `candidate`
            and return True/False if it decided, or None if every
            __subclasshook__ in the MRO returned NotImplemented (meaning
            the normal MRO-membership check should decide instead) -
            matches Python's own ABCMeta.__subclasshook__ protocol, e.g.
            for a Protocol-style duck-typed `issubclass` check."""
            from .interpreter import _c3_mro as _mro, Function as _Fn
            if interp is None:
                return None
            for cur in _mro(parent):
                fn = cur.attrs.get('__subclasshook__')
                if fn is None:
                    continue
                if isinstance(fn, ClassMethodDescriptor):
                    fn = fn.func
                if isinstance(fn, _Fn):
                    bound = _Fn(fn.name, fn.params, fn.body, fn.closure)
                    for _attr_name in ("_default_exprs", "vararg", "kwvar", "kwonly_count", "__doc__"):
                        if hasattr(fn, _attr_name):
                            setattr(bound, _attr_name, getattr(fn, _attr_name))
                    setattr(bound, '_bound_class_only', parent)
                    setattr(bound, '_bound_class', cur)
                    result = bound(interp, [candidate])
                elif callable(fn):
                    result = fn(candidate)
                else:
                    continue
                if result is NotImplemented:
                    return None
                return bool(result)
            return None

        # Structural dunder requirements for the common collections.abc
        # ABCs, mirroring each one's real __subclasshook__ closely
        # enough for the typical case (a class defining the expected
        # dunder methods) - not a full reimplementation of every ABC's
        # exact mixin/edge-case rules.
        _ABC_STRUCTURAL_DUNDERS = {
            'Hashable': ('__hash__',),
            'Sized': ('__len__',),
            'Callable': ('__call__',),
            'Iterable': ('__iter__',),
            'Iterator': ('__iter__', '__next__'),
            'Reversible': ('__reversed__',),
            'Container': ('__contains__',),
            'Collection': ('__len__', '__iter__', '__contains__'),
            'Awaitable': ('__await__',),
        }

        def _el_isinstance_has_attr(obj, name):
            try:
                if isinstance(obj, _ELInstance):
                    obj.get_attr(name, _type_only=True)
                else:
                    obj.get_attr(name)
                return True
            except _RTE:
                return False

        def _el_isinstance_check(obj, cls, interp=None):
            from .interpreter import _c3_mro as _mro, ExceptionClass as _ExcClass
            cls = _unwrap_type(cls)
            if isinstance(cls, tuple):
                return any(_el_isinstance_check(obj, c, interp) for c in cls)
            # EL's global `object` is a plain dict (not an ELClass), but
            # isinstance(x, object) is True for absolutely everything in
            # real Python, matching callable(object)/object() being
            # recognized elsewhere.
            if isinstance(cls, dict) and cls.get('__is_object_base__'):
                return True
            if isinstance(cls, _ELClass):
                hook = _call_subclasshook(interp, cls, obj.cls if isinstance(obj, _ELInstance) else type(obj))
                if hook is not None:
                    return hook
                if not isinstance(obj, _ELInstance):
                    return False
                return any(c is cls for c in _mro(obj.cls))
            if isinstance(cls, _ExcClass):
                # EL placeholder exception classes (ValueError/RuntimeError/
                # BaseException/...) can match either a dict-style EL
                # exception value (via ExceptionClass.is_instance) or a raw
                # Python exception of the same name (e.g. a real ValueError
                # raised by a builtin), the same duality TryExcept already
                # handles when matching a caught exception's type.
                # `except ValueError as e:` binds e as a _ExceptionValue
                # wrapper (not the bare dict), so unwrap it here too -
                # otherwise isinstance(e, ValueError) always returned False
                # for every caught exception.
                from .interpreter import _ExceptionValue as _EV
                obj = obj._exc_dict if isinstance(obj, _EV) else obj
                if cls.is_instance(obj):
                    return True
                py_builtin = __builtins__.get(cls.name) if isinstance(__builtins__, dict) else getattr(__builtins__, cls.name, None)
                if isinstance(py_builtin, type) and issubclass(py_builtin, BaseException):
                    if isinstance(obj, py_builtin):
                        return True
                    tagged = getattr(obj, 'el_pytype', None)
                    if tagged is not None and isinstance(tagged, type) and issubclass(tagged, py_builtin):
                        return True
                return False
            if isinstance(cls, type) and issubclass(cls, BaseException) and not isinstance(obj, cls):
                # A handful of builtin exception names (KeyError, ...)
                # are bound directly to the real Python exception type
                # rather than wrapped in an ExceptionClass - a value
                # EL itself raised for that condition (e.g. a dict
                # subscript miss) is actually a RuntimeErrorEL carrying
                # the real type on `.el_pytype`, not a genuine instance
                # of `cls`, so plain Python isinstance(obj, cls) below
                # would wrongly say False - e.g.
                # `isinstance(e, KeyError)` (or `contextlib.suppress
                # (KeyError)`, which calls isinstance under the hood)
                # returned False for `{}["missing"]`'s KeyError even
                # though `except KeyError:` itself matches it fine.
                tagged = getattr(obj, 'el_pytype', None)
                if tagged is not None and isinstance(tagged, type) and issubclass(tagged, cls):
                    return True
            if isinstance(cls, type):
                # collections.abc's ABCs (Sized, Iterable, Hashable,
                # ...) use structural __subclasshook__ checks (e.g.
                # "does this type define __len__?") - real Python's
                # own isinstance(obj, cls) looks for those as genuine
                # Python attributes on obj, but an ELInstance's EL-
                # level methods (stored in its class's .attrs, not
                # real Python attributes) are invisible to that, so an
                # EL object satisfying the protocol never matched.
                # Replicate the common ABCs' structural checks by hand
                # using EL's own hasattr() against the EL class instead.
                if isinstance(obj, _ELInstance):
                    required = _ABC_STRUCTURAL_DUNDERS.get(getattr(cls, '__name__', None))
                    if required is not None:
                        return all(_el_isinstance_has_attr(obj, name) for name in required)
                    # StrEnum/IntEnum members are real str/int subclass
                    # instances in real Python (class StrEnum(str, Enum)),
                    # but EL has no metaclass to make that a genuine
                    # subclass relationship - special-case the member's
                    # own `_is_str_enum`/`_is_int_enum` marker instead.
                    owner = getattr(obj, '_owner', None)
                    if owner is not None and isinstance(owner, _ELClass):
                        mro_attrs = {}
                        for ancestor in reversed(_mro(owner)):
                            mro_attrs.update(ancestor.attrs)
                        if cls is str and mro_attrs.get('_is_str_enum', False):
                            return True
                        if cls is int and any(a.name in ('IntEnum', 'IntFlag') for a in _mro(owner)):
                            return True
                    # typing.NamedTuple instances are real tuple
                    # subclass instances in Python (unlike
                    # collections.namedtuple here, which is FFI-backed
                    # and already wraps a genuine Python tuple via
                    # PythonObject below) - pure-EL typing.el's
                    # NamedTuple is a plain ELInstance with no such
                    # wrapping, so isinstance(p, tuple) fell through to
                    # a bare (always-False) Python isinstance check.
                    if cls is tuple and any(a.name == 'NamedTuple' for a in _mro(obj.cls)):
                        return True
                # An FFI-wrapped real Python object (e.g. ast.parse()'s
                # return value) carries its real object on .py_obj -
                # isinstance(obj, cls) against the wrapper itself always
                # returned False (PythonObject is never a subclass of
                # whatever real type it wraps), even for an exact-type
                # match like `isinstance(ast.parse(...), ast.Module)`.
                from .ffi import PythonObject as _PyObjForIsinstance
                if isinstance(obj, _PyObjForIsinstance):
                    return isinstance(obj.py_obj, cls)
                return isinstance(obj, cls)
            raise _type_err(f"isinstance() arg 2 must be a class or tuple of classes")

        def _el_issubclass_check(cls, parent, interp=None):
            from .interpreter import _c3_mro as _mro, ExceptionClass as _ExcClass
            cls = _unwrap_type(cls)
            parent = _unwrap_type(parent)
            if isinstance(parent, tuple):
                return any(_el_issubclass_check(cls, p, interp) for p in parent)
            # Every class is a subclass of `object`; `object` itself is
            # only a subclass of `object`.
            if isinstance(parent, dict) and parent.get('__is_object_base__'):
                return True
            if isinstance(cls, dict) and cls.get('__is_object_base__'):
                return isinstance(parent, dict) and parent.get('__is_object_base__')
            if isinstance(cls, _ELClass) and isinstance(parent, _ELClass):
                hook = _call_subclasshook(interp, parent, cls)
                if hook is not None:
                    return hook
                return any(c is parent for c in _mro(cls))
            if isinstance(cls, _ExcClass) and isinstance(parent, _ExcClass):
                # Builtin exception placeholders (ValueError, Exception,
                # BaseException, ...) form a chain via .base.
                cur = cls
                while cur is not None:
                    if cur is parent or cur.name == parent.name:
                        return True
                    cur = cur.base
                return False
            if isinstance(cls, type) and isinstance(parent, type):
                return issubclass(cls, parent)
            # collections.abc's ABCs against an ELClass - same
            # structural-dunder reasoning as _el_isinstance_check above,
            # checked across the ELClass's own MRO (its methods live in
            # each ancestor's .attrs, not real Python attributes, so
            # real Python's issubclass(cls, parent) can't see them).
            if isinstance(cls, _ELClass) and isinstance(parent, type):
                required = _ABC_STRUCTURAL_DUNDERS.get(getattr(parent, '__name__', None))
                if required is not None:
                    mro_attrs = set()
                    for ancestor in _mro(cls):
                        mro_attrs.update(ancestor.attrs.keys())
                    return all(name in mro_attrs for name in required)
                # Matches the isinstance() case above: typing.NamedTuple
                # subclasses are real tuple subclasses in Python.
                if parent is tuple and any(a.name == 'NamedTuple' for a in _mro(cls)):
                    return True
            raise _type_err(f"issubclass() arg 1 must be a class")

        def _callable_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'callable')
            if len(args) != 1:
                raise RuntimeError("callable() takes exactly 1 argument")
            return _el_is_callable(args[0])

        def _isinstance_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'isinstance')
            if len(args) != 2:
                raise RuntimeError("isinstance() takes exactly 2 arguments")
            obj, cls = args[0], args[1]
            if isinstance(cls, _ELInstance):
                raise _type_err("isinstance() arg 2 must be a class or tuple of classes, not an instance")
            return _el_isinstance_check(obj, cls, interp)

        def _issubclass_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'issubclass')
            from .interpreter import ExceptionClass as _ExcClass
            if len(args) != 2:
                raise RuntimeError("issubclass() takes exactly 2 arguments")
            cls, parent = args[0], args[1]
            cls_unwrapped = _unwrap_type(cls)
            is_object_dict = isinstance(cls_unwrapped, dict) and cls_unwrapped.get('__is_object_base__')
            if not is_object_dict and not isinstance(cls_unwrapped, (_ELClass, type, _ExcClass)):
                raise _type_err(f"issubclass() arg 1 must be a class, not {type(cls).__name__}")
            return _el_issubclass_check(cls, parent, interp)

        env.define("callable", _BuiltinFunction('callable', _callable_impl))
        env.define("isinstance", _BuiltinFunction('isinstance', _isinstance_impl))
        env.define("issubclass", _BuiltinFunction('issubclass', _issubclass_impl))

        def _repr_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'repr')
            if len(args) != 1:
                raise RuntimeError("repr() takes exactly 1 argument")
            obj = args[0]
            if isinstance(obj, _ELInstance):
                try:
                    repr_method = obj.get_attr('__repr__', _type_only=True)
                    r = repr_method(interp, [])
                except _RTE:
                    return f"<{obj.cls.name} object at {hex(id(obj))}>"
                if not isinstance(r, str):
                    from .interpreter import _display_type_name as _dtn
                    raise TypeError(f"__repr__ returned non-string (type {_dtn(r)})")
                return r
            if isinstance(obj, _ELClass):
                # A classmethod __repr__ declared directly on the class
                # itself (e.g. enum.el's Enum.__repr__) is the closest EL
                # equivalent of a metaclass __repr__ (real Python's
                # EnumMeta.__repr__ making repr(SomeEnum) ==
                # "<enum 'SomeEnum'>" rather than the generic
                # "<class 'SomeEnum'>" every other plain class falls
                # back to).
                r = interp._try_class_dunder(obj, '__repr__', [])
                if r is not _INTERP_MISSING:
                    if not isinstance(r, str):
                        from .interpreter import _display_type_name as _dtn
                        raise TypeError(f"__repr__ returned non-string (type {_dtn(r)})")
                    return r
                return f"<class '{obj.name}'>"
            if isinstance(obj, dict) and obj.get('__is_object_base__'):
                return "<class 'object'>"
            from .interpreter import _ModuleDict as _ModDict2
            if isinstance(obj, _ModDict2):
                name = obj.get('__name__', '?')
                path = obj.get('__file__')
                return f"<module '{name}' from '{path}'>" if path else f"<module '{name}' (built-in)>"
            # A builtin EL exception instance (e.g. `repr(ValueError("a"))`,
            # before it's ever raised/caught) is a plain {'__type__':
            # ExceptionClass, 'value': ..., 'args': ...} dict - repr it
            # like Python's repr(ValueError("a")) == "ValueError('a')",
            # not the dict's own repr, which leaked '__type__'/'value'/
            # 'args' keys verbatim (see the matching builtin_str/print
            # handling of this same dict shape elsewhere in this file).
            if isinstance(obj, dict) and '__type__' in obj and 'value' in obj:
                name = getattr(obj['__type__'], 'name', 'Exception')
                args = obj.get('args', ())
                return f"{name}({', '.join(repr(a) for a in args)})"
            return repr(obj)

        env.define("repr", _BuiltinFunction('repr', _repr_impl))

        def _id_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'id')
            if len(args) != 1:
                raise RuntimeError("id() takes exactly 1 argument")
            return id(args[0])

        env.define("id", _BuiltinFunction('id', _id_impl))

        def _ascii_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'ascii')
            if len(args) != 1:
                raise RuntimeError("ascii() takes exactly 1 argument")
            obj = args[0]
            if isinstance(obj, _ELInstance):
                try:
                    r = obj.get_attr('__repr__', _type_only=True)(interp, [])
                except _RTE:
                    r = f"<{obj.cls.name} object at {hex(id(obj))}>"
                if not isinstance(r, str):
                    from .interpreter import _display_type_name as _dtn
                    raise TypeError(f"__repr__ returned non-string (type {_dtn(r)})")
                return r.encode('ascii', 'backslashreplace').decode('ascii')
            return ascii(obj)

        env.define("ascii", _BuiltinFunction('ascii', _ascii_impl))

        from .interpreter import _MISSING as _INTERP_MISSING

        def _len_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'len')
            if len(args) != 1:
                raise RuntimeError("len() takes exactly 1 argument")
            obj = args[0]
            r = interp._try_dunder(obj, '__len__', [])
            if r is _INTERP_MISSING:
                # A classmethod __len__ declared directly on an ELClass
                # (not one of its instances) - e.g. enum.el's Enum
                # subclasses, matching real Python's `len(SomeEnum)`
                # (EnumMeta.__len__ counting canonical members), which EL
                # has no metaclass to represent natively.
                r = interp._try_class_dunder(obj, '__len__', [])
            if r is not _INTERP_MISSING:
                if not isinstance(r, int) or isinstance(r, bool):
                    # Real Python's len() requires __len__ to return a
                    # genuine int (bool is excluded despite being an
                    # int subclass) - calling int(r) on it directly
                    # instead raised int()'s own ValueError for a
                    # non-numeric string, uncaught/untagged, rather
                    # than the real, catchable TypeError.
                    from .interpreter import _display_type_name as _dtn
                    raise TypeError(f"'{_dtn(r)}' object cannot be interpreted as an integer")
                if r < 0:
                    raise ValueError("__len__() should return >= 0")
                return r
            try:
                return len(obj)
            except TypeError:
                from .interpreter import ELInstance as _ELI
                if isinstance(obj, _ELI):
                    # Python's raw `len(obj)` names its *internal*
                    # 'ELInstance' wrapper type, not the EL class the
                    # user actually wrote (e.g. 'Foo').
                    raise TypeError(f"object of type '{obj.cls.name}' has no len()")
                raise

        env.define("len", _BuiltinFunction('len', _len_impl))

        def _pow_impl(interp, args, kwargs):
            base = args[0] if len(args) > 0 else kwargs['base']
            exp = args[1] if len(args) > 1 else kwargs['exp']
            mod = args[2] if len(args) > 2 else kwargs.get('mod', None)
            if isinstance(base, _ELInstance):
                if mod is not None:
                    r = interp._try_dunder(base, '__pow__', [exp, mod])
                else:
                    r = interp._try_dunder(base, '__pow__', [exp])
                if r is not _INTERP_MISSING and r is not NotImplemented:
                    return r
            if mod is None and isinstance(exp, _ELInstance):
                r = interp._try_dunder(exp, '__rpow__', [base])
                if r is not _INTERP_MISSING and r is not NotImplemented:
                    return r
            if mod is None:
                return base ** exp
            # Let Python's own 3-arg pow validate that all arguments are
            # integers (raises TypeError for floats/strings instead of
            # the old int() coercion truncating/parsing them).
            return pow(base, exp, mod)

        env.define("pow", _BuiltinFunction('pow', _pow_impl))

        def _bool_impl(interp, args, kwargs):
            if kwargs:
                raise TypeError("bool() takes no keyword arguments")
            if len(args) == 0:
                return False
            if len(args) > 1:
                raise TypeError(f"bool expected at most 1 argument, got {len(args)}")
            return interp.truthy(args[0])

        _bool_builtin = _BuiltinFunction('bool', _bool_impl)
        _bool_builtin._python_type = bool
        env.define("bool", _bool_builtin)

        def _str_impl(interp, args, kwargs):
            # CPython: str() == "", str(object), and str(bytes, encoding[,
            # errors]) decode a bytes-like object. Previously str() raised
            # for zero args, and str(b"ab", "utf-8") raised instead of
            # decoding; extra/unknown arguments were never validated.
            if len(args) > 3:
                raise TypeError(f"str() takes at most 3 arguments ({len(args)} given)")
            obj = _ARG_UNSET
            encoding = _ARG_UNSET
            errors = _ARG_UNSET
            if len(args) >= 1:
                obj = args[0]
            if len(args) >= 2:
                encoding = args[1]
            if len(args) >= 3:
                errors = args[2]
            for k, v in kwargs.items():
                if k == 'object':
                    if obj is not _ARG_UNSET:
                        raise TypeError("str() got multiple values for argument 'object'")
                    obj = v
                elif k == 'encoding':
                    if encoding is not _ARG_UNSET:
                        raise TypeError("str() got multiple values for argument 'encoding'")
                    encoding = v
                elif k == 'errors':
                    if errors is not _ARG_UNSET:
                        raise TypeError("str() got multiple values for argument 'errors'")
                    errors = v
                else:
                    raise TypeError(f"str() got an unexpected keyword argument '{k}'")
            from .interpreter import _display_type_name as _dtn
            if encoding is not _ARG_UNSET and not isinstance(encoding, str):
                raise TypeError(f"str() argument 'encoding' must be str, not {_dtn(encoding)}")
            if errors is not _ARG_UNSET and not isinstance(errors, str):
                raise TypeError(f"str() argument 'errors' must be str, not {_dtn(errors)}")
            if obj is _ARG_UNSET:
                return ""
            if encoding is not _ARG_UNSET or errors is not _ARG_UNSET:
                if not isinstance(obj, (bytes, bytearray, memoryview)):
                    raise TypeError(
                        f"decoding to str: need a bytes-like object, {_dtn(obj)} found"
                    )
                enc = "utf-8" if encoding is _ARG_UNSET else encoding
                err = "strict" if errors is _ARG_UNSET else errors
                return bytes(obj).decode(enc, err)
            r = interp._try_dunder(obj, '__str__', [])
            if r is not _INTERP_MISSING:
                if not isinstance(r, str):
                    from .interpreter import _display_type_name as _dtn
                    raise TypeError(f"__str__ returned non-string (type {_dtn(r)})")
                return r
            # Python's str() falls back to __repr__ when a class defines
            # only that one, not __str__.
            r = interp._try_dunder(obj, '__repr__', [])
            if r is not _INTERP_MISSING:
                if not isinstance(r, str):
                    from .interpreter import _display_type_name as _dtn
                    raise TypeError(f"__repr__ returned non-string (type {_dtn(r)})")
                return r
            if isinstance(obj, _ELClass):
                # Same classmethod-dunder fallback as repr() above - a
                # class with a classmethod __repr__ (e.g. enum.el's
                # Enum.__repr__) must make str(SomeEnum) match
                # repr(SomeEnum), exactly like Python's str() falling
                # back to __repr__ for instances just above.
                r = interp._try_class_dunder(obj, '__repr__', [])
                if r is not _INTERP_MISSING:
                    if not isinstance(r, str):
                        from .interpreter import _display_type_name as _dtn
                        raise TypeError(f"__repr__ returned non-string (type {_dtn(r)})")
                    return r
            if callable(obj) and not isinstance(obj, type):
                python_type = getattr(obj, '_python_type', None)
                if python_type is not None:
                    return f"<class '{python_type.__name__}'>"
            # A builtin EL exception instance (e.g. `str(ValueError("a"))`,
            # before it's ever raised/caught) is a plain {'__type__':
            # ExceptionClass, 'value': ...} dict - str() on it must give
            # the message itself (matching Python's
            # str(ValueError("a")) == "a"), not the dict's own repr.
            if isinstance(obj, dict) and '__type__' in obj and 'value' in obj:
                value = obj['value']
                return '' if value is None else str(value)
            if isinstance(obj, dict) and obj.get('__is_object_base__'):
                return "<class 'object'>"
            from .interpreter import _ModuleDict as _ModDict3
            if isinstance(obj, _ModDict3):
                name = obj.get('__name__', '?')
                path = obj.get('__file__')
                return f"<module '{name}' from '{path}'>" if path else f"<module '{name}' (built-in)>"
            return str(obj)

        _str_bf = _BuiltinFunction('str', _str_impl)
        _str_bf._python_type = str  # type: ignore[attr-defined]
        env.define("str", _str_bf)

        def _int_impl(interp, args, kwargs):
            from .interpreter import _wrap_native_exc
            # CPython's int() accepts at most two positional arguments and
            # also allows the radix to be passed as the keyword `base=`.
            # The old code ignored keywords entirely, so int("10", base=2)
            # silently returned 10 instead of parsing base 2, int(x=5)
            # returned 0, and extra positional arguments were dropped.
            if len(args) > 2:
                raise TypeError(f"int() takes at most 2 arguments ({len(args)} given)")
            unexpected = [k for k in kwargs if k != 'base']
            if unexpected:
                raise TypeError(f"int() got an unexpected keyword argument '{unexpected[0]}'")
            if len(args) == 0:
                if 'base' in kwargs:
                    raise TypeError("int() missing string argument")
                return 0
            obj = args[0]
            if len(args) > 1 and 'base' in kwargs:
                raise TypeError("int() got multiple values for argument 'base'")
            base_given = len(args) > 1 or 'base' in kwargs
            base = args[1] if len(args) > 1 else kwargs.get('base')
            if isinstance(obj, _ELInstance) and not base_given:
                from .interpreter import _display_type_name as _dtn
                r = interp._try_dunder(obj, '__int__', [])
                if r is not _INTERP_MISSING:
                    if not isinstance(r, int) or isinstance(r, bool):
                        raise TypeError(f"__int__ returned non-int (type {_dtn(r)})")
                    return r
                r = interp._try_dunder(obj, '__index__', [])
                if r is not _INTERP_MISSING:
                    if not isinstance(r, int) or isinstance(r, bool):
                        raise TypeError(f"__index__ returned non-int (type {_dtn(r)})")
                    return r
                raise RuntimeError(f"int() argument must be a string, a bytes-like object or a real number, not '{obj.cls.name}'")
            try:
                if base_given:
                    return int(obj, base)
                return int(obj)
            except (ValueError, TypeError) as e:
                raise _wrap_native_exc(e)

        _int_bf = _BuiltinFunction('int', _int_impl)
        _int_bf._python_type = int  # type: ignore[attr-defined]
        env.define("int", _int_bf)

        def _float_impl(interp, args, kwargs):
            from .interpreter import _wrap_native_exc
            # CPython's float() takes at most one positional argument and
            # no keyword arguments. Previously keywords were ignored
            # entirely (float(x=1) returned 0.0) and extra positional
            # arguments were silently dropped (float(1, 2) returned 1.0).
            if kwargs:
                raise TypeError(f"float() takes no keyword arguments")
            if len(args) > 1:
                raise TypeError(f"float() takes at most 1 argument ({len(args)} given)")
            if len(args) == 0:
                return 0.0
            obj = args[0]
            if isinstance(obj, _ELInstance):
                from .interpreter import _display_type_name as _dtn
                r = interp._try_dunder(obj, '__float__', [])
                if r is not _INTERP_MISSING:
                    # CPython requires __float__ to return an actual float
                    # (int/bool are rejected with this TypeError, matching
                    # "C.__float__ returned non-float (type int)").
                    if not isinstance(r, float):
                        raise TypeError(f"{obj.cls.name}.__float__ returned non-float (type {_dtn(r)})")
                    return r
                r = interp._try_dunder(obj, '__index__', [])
                if r is not _INTERP_MISSING:
                    if not isinstance(r, int) or isinstance(r, bool):
                        raise TypeError(f"__index__ returned non-int (type {_dtn(r)})")
                    return float(r)
                raise RuntimeError(f"float() argument must be a string or a real number, not '{obj.cls.name}'")
            try:
                return float(obj)
            except (ValueError, TypeError) as e:
                raise _wrap_native_exc(e)

        _float_bf = _BuiltinFunction('float', _float_impl)
        _float_bf._python_type = float  # type: ignore[attr-defined]
        env.define("float", _float_bf)

        def _is_stop_iteration(exc_obj):
            """True if a UserExceptionEL value represents StopIteration."""
            return (isinstance(exc_obj, dict) and
                    isinstance(exc_obj.get('__type__'), object) and
                    getattr(exc_obj.get('__type__'), 'name', None) == 'StopIteration')

        class _ELIteratorAdapter:
            """Wraps an ELInstance iterator so Python for-loops can drive it."""
            def __init__(self, el_iter, interp_ref):
                self._el_iter = el_iter
                self._interp = interp_ref

            def __iter__(self):
                return self

            def __next__(self):
                try:
                    next_method = self._el_iter.get_attr('__next__', _type_only=True)
                except _RTE:
                    raise TypeError(f"EL iterator has no __next__ method")
                try:
                    return next_method(self._interp, [])
                except _UExc as ue:
                    if _is_stop_iteration(ue.value):
                        raise StopIteration
                    raise

        def _getitem_iter(obj, interp_ref):
            """Old-style iteration protocol fallback: iterate via
            __getitem__(0), __getitem__(1), ... until it raises an
            IndexError-tagged error, matching Python's behavior for
            classes that define __getitem__ but not __iter__."""
            getitem = obj.get_attr('__getitem__', _type_only=True)
            i = 0
            while True:
                try:
                    yield getitem(interp_ref, [i])
                except IndexError:
                    return
                except _RTE as e:
                    if getattr(e, 'el_pytype', None) is IndexError:
                        return
                    raise
                except _UExc as ue:
                    exc_val = ue.value
                    exc_type = exc_val.get('__type__') if isinstance(exc_val, dict) else None
                    if exc_type is not None and getattr(exc_type, 'name', None) == 'IndexError':
                        return
                    raise
                i += 1

        def _check_iter_result(el_iter_obj, interp_ref):
            """Validate what an EL __iter__ dunder returned. Real Python's
            iter() requires an actual iterator (has __next__), raising
            TypeError if __iter__ returns merely an iterable like a list -
            previously EL returned such a value directly, so `for`/iter()
            silently re-iterated it instead of raising."""
            if isinstance(el_iter_obj, _ELInstance):
                try:
                    el_iter_obj.get_attr('__next__', _type_only=True)
                except _RTE:
                    raise _type_err(
                        f"iter() returned non-iterator of type '{el_iter_obj.cls.name}'"
                    )
                return _ELIteratorAdapter(el_iter_obj, interp_ref)
            if not hasattr(el_iter_obj, '__next__'):
                raise _type_err(
                    f"iter() returned non-iterator of type '{type(el_iter_obj).__name__}'"
                )
            return el_iter_obj

        def _make_iterable(obj, interp_ref):
            """Return a Python iterable for any EL object."""
            if isinstance(obj, _ELClass):
                from .interpreter import _c3_mro, Function as _ELFunction
                # Iterating a *class* itself (e.g. `list(Color)`/`for m in
                # Color:` for an Enum subclass) dispatches a classmethod
                # __iter__ defined anywhere in its MRO - unlike instance
                # __iter__, this never went through get_attr/_try_dunder
                # at all, so `__iter__` on a class was simply invisible to
                # every iteration entry point (list()/tuple()/iter()/for).
                for cur in _c3_mro(obj):
                    if '__iter__' in cur.attrs:
                        fn = cur.attrs['__iter__']
                        if isinstance(fn, ClassMethodDescriptor):
                            fn = fn.func
                        if isinstance(fn, _ELFunction):
                            bound = _ELFunction(fn.name, fn.params, fn.body, fn.closure)
                            for _attr_name in ("_default_exprs", "vararg", "kwvar", "kwonly_count", "__doc__"):
                                if hasattr(fn, _attr_name):
                                    setattr(bound, _attr_name, getattr(fn, _attr_name))
                            setattr(bound, '_bound_class_only', obj)
                            setattr(bound, '_bound_class', cur)
                            el_iter_obj = bound(interp_ref, [])
                        elif callable(fn):
                            el_iter_obj = fn(obj)
                        else:
                            continue
                        return _check_iter_result(el_iter_obj, interp_ref)
                raise _type_err(f"'{obj.name}' object is not iterable")
            if isinstance(obj, _ELInstance):
                try:
                    iter_method = obj.get_attr('__iter__', _type_only=True)
                except _RTE:
                    try:
                        obj.get_attr('__getitem__', _type_only=True)
                    except _RTE:
                        raise _type_err(f"'{obj.cls.name}' object is not iterable")
                    return _getitem_iter(obj, interp_ref)
                el_iter_obj = iter_method(interp_ref, [])
                return _check_iter_result(el_iter_obj, interp_ref)
            if obj is None or not hasattr(obj, '__iter__'):
                raise _type_err(f"object of type '{type(obj).__name__}' is not iterable")
            return iter(obj)

        def _raise_stop_iteration(interp, value=None):
            """Raise EL StopIteration via the normal UserExceptionEL mechanism,
            carrying the generator's return value (e.value in real Python)."""
            stop_cls = interp.globals.get('StopIteration')
            raise _UExc(stop_cls(value))

        def _iter_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'iter')
            if not (1 <= len(args) <= 2):
                raise RuntimeError("iter() takes 1 or 2 arguments")
            obj = args[0]
            if len(args) == 2:
                # Two-argument form iter(callable, sentinel): Python calls
                # the callable directly with no args, so an EL callable
                # must be wrapped into a plain Python callable first. An
                # ELInstance with __call__ is not natively callable from
                # Python's perspective, so don't gate the wrap on the
                # native callable() check.
                wrapped = interp._as_native_callable(obj)
                return iter(wrapped, args[1])
            return _make_iterable(obj, interp)

        def _next_impl(interp, args, kwargs):
            _reject_kwargs(kwargs, 'next')
            if not (1 <= len(args) <= 2):
                raise RuntimeError("next() takes 1 or 2 arguments")
            it = args[0]
            has_default = len(args) == 2
            default = args[1] if has_default else None
            if isinstance(it, _ELIteratorAdapter):
                try:
                    return next(it)
                except StopIteration as e:
                    if has_default:
                        return default
                    _raise_stop_iteration(interp, e.value)
            if isinstance(it, _ELInstance):
                try:
                    next_method = it.get_attr('__next__', _type_only=True)
                except _RTE:
                    raise _type_err(f"'{it.cls.name}' object is not an iterator")
                try:
                    return next_method(interp, [])
                except _UExc as ue:
                    if _is_stop_iteration(ue.value):
                        if has_default:
                            return default
                        raise
                    raise
            try:
                return next(it)
            except StopIteration as e:
                if has_default:
                    return default
                _raise_stop_iteration(interp, e.value)

        env.define("iter", _BuiltinFunction('iter', _iter_impl))
        env.define("next", _BuiltinFunction('next', _next_impl))

        def _dunder_import_impl(interp, args, kwargs):
            if not args:
                raise RuntimeError("__import__() takes at least 1 argument")
            name = args[0]
            if not isinstance(name, str):
                raise RuntimeError("__import__() argument 'name' must be a string")
            return interp.load_module(name)

        env.define("__import__", _BuiltinFunction('__import__', _dunder_import_impl))

        async def _anext_coro(anext_interp, obj, has_default, default):
            from .interpreter import _resolve_aiter
            resolved = _resolve_aiter(anext_interp, obj) if isinstance(obj, (_ELInstance, _ELClass)) else obj
            target = resolved if resolved is not None else obj
            try:
                if hasattr(target, '__anext__'):
                    return await target.__anext__()
                raise _type_err(f"'{type(target).__name__}' object is not an async iterator")
            except StopAsyncIteration:
                if has_default:
                    return default
                raise

        def _anext_impl(interp, args, kwargs):
            if len(args) not in (1, 2):
                raise _RTE("anext expected 1 or 2 arguments")
            has_default = len(args) == 2
            default = args[1] if has_default else None
            # Returns a coroutine - the caller's `await anext(x)` awaits
            # it the same way as any other EL-callable-returned coroutine.
            return _anext_coro(interp, args[0], has_default, default)

        env.define("anext", _BuiltinFunction('anext', _anext_impl))

        def _aiter_impl(interp, args, kwargs):
            if len(args) != 1:
                raise _RTE("aiter() takes exactly 1 argument")
            from .interpreter import _resolve_aiter
            resolved = _resolve_aiter(interp, args[0])
            if resolved is None:
                raise _type_err(f"'{type(args[0]).__name__}' object is not an async iterable")
            return resolved

        env.define("aiter", _BuiltinFunction('aiter', _aiter_impl))

        # Expose adapter factory for the interpreter's for-loop
        env._el_make_iterable = _make_iterable  # type: ignore[attr-defined]
    else:
        # Fallback (should not happen in normal interpreter usage)
        env.define("sorted", lambda seq, key=None, reverse=False: el_sorted(None, seq, key, reverse))
        env.define("map", lambda fn, seq: el_map(None, fn, seq))
        env.define("filter", lambda fn, seq: el_filter(None, fn, seq))
        env.define("reduce", lambda fn, seq, *rest: el_reduce(None, fn, seq, *rest))
    env.define("read_text", read_text)
    env.define("write_text", write_text)
    env.define("json_loads", json_loads)
    env.define("json_dumps", json_dumps)
    env.define("read_json", read_json)
    env.define("write_json", write_json)
    env.define("sleep", sleep)
    env.define("time_now", time_now)
    env.define("getenv", getenv)
    env.define("os_sep", os_sep)
    env.define("os_getcwd", os_getcwd)
    env.define("file_exists", file_exists)
    env.define("file_size", file_size)
    env.define("is_file", is_file)
    env.define("is_dir", is_dir)
    env.define("list_dir", list_dir)
    env.define("mkdir", mkdir)
    env.define("remove_file", remove_file)
    env.define("startswith", startswith)
    env.define("endswith", endswith)

    # Async utilities
    def async_gather(*coros):
        """Run multiple coroutines concurrently and return their results as a list.
        This function returns a coroutine that should be awaited."""
        import asyncio
        # Return a coroutine that can be awaited
        async def _gather():
            return await asyncio.gather(*coros)
        return _gather()

    env.define("gather", async_gather)

    # Math conveniences
    env.define("sqrt", math.sqrt)
    env.define("sin", math.sin)
    env.define("cos", math.cos)

    # Descriptor protocol support
    # Create instances that can be called as decorators
    property_factory = PropertyDescriptor()  # Empty instance that acts as decorator factory
    staticmethod_factory = StaticMethodDescriptor()
    classmethod_factory = ClassMethodDescriptor()
    cached_property_factory = CachedPropertyDescriptor()  # Empty instance that acts as decorator factory

    env.define("property", property_factory)
    env.define("staticmethod", staticmethod_factory)
    env.define("classmethod", classmethod_factory)
    env.define("cached_property", cached_property_factory)

    def _bind_method_to_instance(func, obj):
        """Binds a plain (unbound) Function to `obj` as its implicit
        `self`, returning a callable usable exactly like a normal bound
        method - e.g. for a pure-EL library (enum.el's _EnumMember)
        that needs to dispatch a lookalike-but-unrelated class's own
        user-defined methods onto one of its own wrapper instances,
        which normal instance-attribute dispatch can't do since `obj`
        isn't actually an instance of the class that defines `func`."""
        from .interpreter import Function as _BindFn, bind_function as _bind_fn, ELInstance as _BindELInst
        if not isinstance(func, _BindFn) or not isinstance(obj, _BindELInst):
            return func
        return _bind_fn(func, obj)

    env.define("_bind_method_to_instance", _bind_method_to_instance)
    env.define("ord", builtin_ord)
    env.define("chr", builtin_chr)
    def _bytes_impl(interp, args, kwargs):
        if len(args) > 3:
            raise TypeError(f"bytes() takes at most 3 arguments ({len(args)} given)")
        source = _ARG_UNSET
        encoding = _ARG_UNSET
        errors = _ARG_UNSET
        if len(args) >= 1:
            source = args[0]
        if len(args) >= 2:
            encoding = args[1]
        if len(args) >= 3:
            errors = args[2]
        kw = dict(kwargs)
        if 'source' in kw:
            if source is not _ARG_UNSET:
                raise TypeError("bytes() got multiple values for argument 'source'")
            source = kw.pop('source')
        if 'encoding' in kw:
            if encoding is not _ARG_UNSET:
                raise TypeError("bytes() got multiple values for argument 'encoding'")
            encoding = kw.pop('encoding')
        if 'errors' in kw:
            if errors is not _ARG_UNSET:
                raise TypeError("bytes() got multiple values for argument 'errors'")
            errors = kw.pop('errors')
        if kw:
            bad = next(iter(kw))
            raise TypeError(f"bytes() got an unexpected keyword argument '{bad}'")
        _check_bytes_text_args(source, encoding, errors, "bytes")
        x = source
        from .interpreter import ELInstance as _BELInst, _MISSING as _BMISSING
        if isinstance(x, _BELInst):
            # bytes(x) dispatches __bytes__ first, like real Python -
            # builtin_bytes had no interpreter reference at all, so it
            # could never dispatch any EL dunder and always fell
            # straight to trying to iterate x as a sequence of ints.
            r = interp._try_dunder(x, '__bytes__', [])
            if r is not _BMISSING:
                if not isinstance(r, bytes):
                    from .interpreter import _display_type_name as _dtn
                    raise TypeError(f"__bytes__ returned non-bytes (type {_dtn(r)})")
                return r
        return builtin_bytes(source, encoding, errors)

    def _bytearray_impl(interp, args, kwargs):
        if len(args) > 3:
            raise TypeError(f"bytearray() takes at most 3 arguments ({len(args)} given)")
        source = _ARG_UNSET
        encoding = _ARG_UNSET
        errors = _ARG_UNSET
        if len(args) >= 1:
            source = args[0]
        if len(args) >= 2:
            encoding = args[1]
        if len(args) >= 3:
            errors = args[2]
        kw = dict(kwargs)
        if 'source' in kw:
            if source is not _ARG_UNSET:
                raise TypeError("bytearray() got multiple values for argument 'source'")
            source = kw.pop('source')
        if 'encoding' in kw:
            if encoding is not _ARG_UNSET:
                raise TypeError("bytearray() got multiple values for argument 'encoding'")
            encoding = kw.pop('encoding')
        if 'errors' in kw:
            if errors is not _ARG_UNSET:
                raise TypeError("bytearray() got multiple values for argument 'errors'")
            errors = kw.pop('errors')
        if kw:
            bad = next(iter(kw))
            raise TypeError(f"bytearray() got an unexpected keyword argument '{bad}'")
        return builtin_bytearray(source, encoding, errors)

    _bytes_bf = _BuiltinFunction('bytes', _bytes_impl) if _BuiltinFunction is not None else builtin_bytes
    if _BuiltinFunction is not None:
        _bytes_bf._python_type = bytes  # type: ignore[attr-defined]
    else:
        builtin_bytes._python_type = bytes  # type: ignore[attr-defined]
    env.define("bytes", _bytes_bf)
    _bytearray_bf = _BuiltinFunction('bytearray', _bytearray_impl) if _BuiltinFunction is not None else builtin_bytearray
    if _BuiltinFunction is not None:
        _bytearray_bf._python_type = bytearray  # type: ignore[attr-defined]
    else:
        builtin_bytearray._python_type = bytearray  # type: ignore[attr-defined]
    env.define("bytearray", _bytearray_bf)
    env.define("bytes_fromhex", builtin_bytes_fromhex)
    env.define("str_encode", builtin_str_encode)
    env.define("memoryview", memoryview)
    env.define("open", builtin_open)
    if _BuiltinFunction is not None:
        env.define("format", _BuiltinFunction('format', _format_impl))
    else:
        env.define("format", builtin_format)
    env.define("hash", builtin_hash)

    def _copy_impl(interp, args, kwargs):
        # Backs copy.el's copy()/deepcopy(). Implemented as a genuine
        # builtin (not a Python-FFI module) specifically so ELInstance
        # never crosses the FFI boundary, which flattens it into a bare
        # dict (losing its class) via el_to_python - going through
        # Python's own copy.copy()/deepcopy() directly here instead
        # works correctly for ELInstance because of its __deepcopy__
        # (shares cls/_interp, only deep-copies fields).
        import copy as _py_copy
        x = args[0]
        deep = args[1] if len(args) > 1 else kwargs.get('deep', False)
        memo = args[2] if len(args) > 2 else kwargs.get('memo', None)
        if memo is None:
            memo = {}
        from .interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
        if isinstance(x, _ELInst):
            dunder = '__deepcopy__' if deep else '__copy__'
            r = interp._try_dunder(x, dunder, [memo] if deep else [])
            if r is not _DUNDER_MISSING:
                return r
            state = interp._try_dunder(x, '__getstate__', [])
            if state is not _DUNDER_MISSING:
                new = _ELInst.__new__(_ELInst)
                new.cls = x.cls
                new.fields = {}
                if hasattr(x, '_interp'):
                    new._interp = x._interp
                copied_state = _py_copy.deepcopy(state) if deep else state
                r = interp._try_dunder(new, '__setstate__', [copied_state])
                if r is _DUNDER_MISSING and isinstance(copied_state, dict):
                    new.fields.update(copied_state)
                return new
            if deep:
                return _py_copy.deepcopy(x)
            new = _ELInst.__new__(_ELInst)
            new.cls = x.cls
            new.fields = dict(x.fields) if x.fields is not None else {}
            if hasattr(x, '_interp'):
                new._interp = x._interp
            return new
        return _py_copy.deepcopy(x) if deep else _py_copy.copy(x)

    if _BuiltinFunction is not None:
        env.define("__copy_dispatch", _BuiltinFunction('__copy_dispatch', _copy_impl))

    def builtin_vars(x: Any = None) -> Any:
        from .interpreter import ELInstance as _ELInst, ELClass as _ELCls, _ModuleDict as _ModDict
        if x is None:
            return env.values
        if isinstance(x, _ELInst):
            return x.fields if x.fields is not None else {}
        if isinstance(x, _ELCls):
            # vars(SomeClass) must give the class's own EL-level
            # namespace (.attrs) - falling through to the generic
            # hasattr(x, '__dict__') branch below instead returned
            # ELClass's own Python dataclass __dict__ (its
            # name/base/attrs/extra_bases fields), not the EL class's
            # actual members at all.
            return x.attrs
        if isinstance(x, _ModDict):
            # An EL module's namespace dict is its __dict__, live like
            # Python's module.__dict__ - not the empty instance __dict__
            # a dict subclass has.
            return x
        if hasattr(x, '__dict__'):
            return dict(x.__dict__)
        raise TypeError(f"vars() argument must have __dict__ attribute")

    env.define("vars", builtin_vars)

    def _dir_impl(interp, args, kwargs):
        _reject_kwargs(kwargs, 'dir')
        if len(args) > 1:
            raise TypeError(f"dir expected at most 1 argument, got {len(args)}")
        from .interpreter import ELInstance as _ELInst, ELClass as _ELCls, _ModuleDict as _ModDict, _c3_mro as _mro, _MISSING as _DIR_MISSING
        if not args:
            return sorted(env.values.keys())
        x = args[0]
        if isinstance(x, _ModDict):
            return sorted(x.keys())
        if isinstance(x, _ELInst):
            r = interp._try_dunder(x, '__dir__', [])
            if r is not _DIR_MISSING:
                return sorted(list(r))
            names = set(x.fields.keys() if x.fields else ())
            for cur in _mro(x.cls):
                names.update(cur.attrs.keys())
            return sorted(names)
        if isinstance(x, _ELCls):
            names = set()
            for cur in _mro(x):
                names.update(cur.attrs.keys())
            return sorted(names)
        return sorted(dir(x))

    if _BuiltinFunction is not None:
        env.define("dir", _BuiltinFunction('dir', _dir_impl))

    def _globals_impl(interp, args, kwargs):
        # Live module-globals dict (like Python's globals()).
        if kwargs:
            raise TypeError("globals() takes no keyword arguments")
        if args:
            raise TypeError(f"globals() takes no arguments ({len(args)} given)")
        return interp.globals.values

    def _locals_impl(interp, args, kwargs):
        # Live dict of the current scope (like Python's locals()).
        if kwargs:
            raise TypeError("locals() takes no keyword arguments")
        if args:
            raise TypeError(f"locals() takes no arguments ({len(args)} given)")
        return interp.env.values

    if _BuiltinFunction is not None:
        env.define("globals", _BuiltinFunction('globals', _globals_impl))
        env.define("locals", _BuiltinFunction('locals', _locals_impl))

    def _make_eval_env(interp, g=_ARG_UNSET, l=_ARG_UNSET):
        from .interpreter import Env as _Env
        if g is _ARG_UNSET and l is _ARG_UNSET:
            return interp.env
        if g is _ARG_UNSET or g is None:
            g = interp.globals.values
        if l is _ARG_UNSET or l is None:
            l = g
        if not isinstance(g, dict) or not isinstance(l, dict):
            raise TypeError("globals and locals must be dicts")
        g_env = _Env(parent=interp.globals)
        g_env.values = g
        if l is g:
            return g_env
        l_env = _Env(parent=g_env)
        l_env.values = l
        return l_env

    class _CompiledCode:
        """Minimal stand-in for a real Python code object - EL's eval()/
        exec() already just re-lex/parse their string `source` argument
        each time rather than working with real bytecode, so compile()
        just remembers the source/filename/mode for eval()/exec() to
        unwrap later, instead of doing any actual compilation work."""
        def __init__(self, source, filename, mode):
            self.source = source
            self.co_filename = filename
            self.mode = mode

        def __repr__(self):
            return f"<code object <module> at compile, file \"{self.co_filename}\">"

    def _compile_impl(interp, args, kwargs):
        kw = dict(kwargs)
        # flags/dont_inherit/optimize are accepted (matching real
        # compile()'s signature) but meaningless here, since there's no
        # real bytecode compilation step to apply them to.
        for _extra in ('flags', 'dont_inherit', 'optimize'):
            kw.pop(_extra, None)
        if kw:
            bad = next(iter(kw))
            raise TypeError(f"compile() got an unexpected keyword argument '{bad}'")
        if len(args) < 3:
            raise TypeError(f"compile() missing required argument (given {len(args)})")
        if len(args) > 3:
            raise TypeError(f"compile() takes at most 3 positional arguments ({len(args)} given)")
        source, filename, mode = args[0], args[1], args[2]
        if not isinstance(source, str):
            raise TypeError("compile() arg 1 must be a string")
        if mode not in ('exec', 'eval', 'single'):
            raise ValueError("compile() mode must be 'exec', 'eval' or 'single'")
        return _CompiledCode(source, filename, mode)

    if _BuiltinFunction is not None:
        env.define("compile", _BuiltinFunction('compile', _compile_impl))

    def _parse_eval_exec_args(fname, args, kwargs):
        if len(args) > 3:
            raise TypeError(f"{fname}() takes at most 3 arguments ({len(args)} given)")
        kw = dict(kwargs)
        source = args[0] if len(args) >= 1 else _ARG_UNSET
        # A compile()d code object is accepted in place of a source
        # string, the same way real eval()/exec() do - but (matching
        # CPython) only with a matching mode: a code object compiled
        # with mode='exec' can't be eval()'d and vice versa.
        if isinstance(source, _CompiledCode):
            wrong_mode = ('eval' if fname == 'exec' else 'exec')
            if source.mode == wrong_mode:
                raise TypeError(f"{fname}() cannot {fname} a code object compiled with mode='{source.mode}'")
            source = source.source
        if 'globals' in kw:
            if len(args) >= 2:
                raise TypeError(f"{fname}() got multiple values for argument 'globals'")
            g = kw.pop('globals')
        else:
            g = args[1] if len(args) >= 2 else _ARG_UNSET
        if 'locals' in kw:
            if len(args) >= 3:
                raise TypeError(f"{fname}() got multiple values for argument 'locals'")
            l = kw.pop('locals')
        else:
            l = args[2] if len(args) >= 3 else _ARG_UNSET
        if kw:
            bad = next(iter(kw))
            raise TypeError(f"{fname}() got an unexpected keyword argument '{bad}'")
        if source is _ARG_UNSET:
            raise TypeError(f"{fname}() missing required argument 'source' (pos 1)")
        if not isinstance(source, str):
            raise TypeError(f"{fname}() arg 1 must be a string")
        return source, g, l

    def _eval_impl(interp, args, kwargs):
        source, g, l = _parse_eval_exec_args('eval', args, kwargs)
        from .lexer import Lexer as _L
        from .parser import Parser as _P
        try:
            expr = _P(_L(source).lex()).expression()
        except Exception as e:
            raise RuntimeError(f"eval() syntax error: {e}")
        env = _make_eval_env(interp, g, l)
        prev = interp.env
        interp.env = env
        try:
            return interp.eval_expr(expr)
        finally:
            interp.env = prev

    def _exec_impl(interp, args, kwargs):
        source, g, l = _parse_eval_exec_args('exec', args, kwargs)
        from .lexer import Lexer as _L
        from .parser import Parser as _P
        try:
            prog = _P(_L(source).lex()).parse()
        except Exception as e:
            raise RuntimeError(f"exec() syntax error: {e}")
        env = _make_eval_env(interp, g, l)
        prev = interp.env
        interp.env = env
        try:
            interp.exec_block(prog, env)
        finally:
            interp.env = prev
        return None

    if _BuiltinFunction is not None:
        env.define("eval", _BuiltinFunction('eval', _eval_impl))
        env.define("exec", _BuiltinFunction('exec', _exec_impl))

    if _BuiltinFunction is not None:
        env.define("round", _BuiltinFunction('round', _round_impl))
        env.define("divmod", _BuiltinFunction('divmod', _divmod_impl))
    else:
        env.define("round", builtin_round)
        env.define("divmod", builtin_divmod)
        env.define("pow", builtin_pow)
