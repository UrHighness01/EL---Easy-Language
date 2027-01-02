from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, cast, Callable, TYPE_CHECKING
import asyncio
import sys
import threading
import queue
from inspect import iscoroutine

from .ast_nodes import (
    Assign,
    AssignExpr,
    AttrAssign,
    DestructureAssign,
    DestructureAssignNested,
    Binary,
    Block,
    Call,
    Expr,
    ExprStmt,
    ClassDef,
    For,
    FuncDef,
    If,
    Index,
    IndexAssign,
    SliceExpr,
    ListLiteral,
    DictLiteral,
    SetLiteral,
    TupleLiteral,
    ListComprehension,
    DictComprehension,
    SetComprehension,
    GeneratorExpression,
    StarPattern,
    Spread,
    InterpString,
    FormattedValue,
    Literal,
    Lambda,
    Return,
    Break,
    Continue,
    PassStmt,
    AnnAssign,
    AssertStmt,
    RaiseStmt,
    DelStmt,
    GlobalStmt,
    NonlocalStmt,
    TryExcept,
    ImportStmt,
    FromImportStmt,
    With,
    Match,
    Case as CaseNode,
    Pattern as PatternNode,
    WildcardPattern,
    LiteralPattern,
    VarPattern,
    TuplePattern,
    DictPattern,
    OrPattern,
    Await,
    StarRestPattern,
    Stmt,
    Unary,
    Var,
    While,
)


# BaseExceptionGroup/ExceptionGroup are only real Python builtins
# since 3.11 - EL's CI matrix still supports 3.9/3.10, where the bare
# name raises NameError. An empty tuple makes isinstance(x, ()) always
# False on those versions, exactly the "doesn't exist, so it never
# matches" fallback used elsewhere in this file (e.g. asyncio.Barrier/
# TaskGroup's own getattr(..., None) gating).
try:
    BaseExceptionGroup = BaseExceptionGroup  # noqa: F821 - real builtin on 3.11+
except NameError:
    BaseExceptionGroup = ()  # type: ignore[assignment,misc]

_MISSING = object()  # sentinel for dunder dispatch fallback

class RuntimeErrorEL(Exception):
    pass

def _type_error(msg: str) -> RuntimeErrorEL:
    """RuntimeErrorEL tagged so an EL `except TypeError:` can match it - see
    el_pytype handling in TryExcept's exception-matching code."""
    err = RuntimeErrorEL(msg)
    err.el_pytype = TypeError
    return err

def _posonly_kwarg_error(fn, offending_names) -> str:
    """CPython's exact message for passing positional-only parameter(s) by
    keyword: "f() got some positional-only arguments passed as keyword
    arguments: 'a, b'" - names all offenders together (in signature order),
    not just the first one found."""
    fn_name = getattr(fn, 'name', None) or '<lambda>'
    joined = ", ".join(offending_names)
    return f"{fn_name}() got some positional-only arguments passed as keyword arguments: '{joined}'"


def _context_manager_type_error(mgr) -> "RuntimeErrorEL":
    return _type_error(
        f"'{_display_type_name(mgr)}' object does not support the context "
        "manager protocol (missed __exit__ method)"
    )

def _async_context_manager_type_error(mgr) -> "RuntimeErrorEL":
    return _type_error(
        f"'{_display_type_name(mgr)}' object does not support the "
        "asynchronous context manager protocol (missed __aexit__ method)"
    )

def _async_iteration_type_error(obj) -> "RuntimeErrorEL":
    return _type_error(
        f"'async for' requires an object with __aiter__ method, got {_display_type_name(obj)}"
    )

def _iteration_type_error(obj) -> "RuntimeErrorEL":
    return _type_error(f"'{_display_type_name(obj)}' object is not iterable")

def _await_type_error(obj) -> "RuntimeErrorEL":
    return _type_error(f"'{_display_type_name(obj)}' object can't be awaited")

def _not_callable_type_error(fn) -> "RuntimeErrorEL":
    return _type_error(f"'{_display_type_name(fn)}' object is not callable")

def _display_type_name(v: Any) -> str:
    """Name to show in a "'<name>' and '<name>'" operand-type error - an
    EL instance's own class name (e.g. 'Celsius'), not the interpreter's
    internal 'ELInstance' wrapper type."""
    if isinstance(v, ELInstance):
        return v.cls.name
    return type(v).__name__

def _check_index_result(r: Any) -> int:
    """Validate an EL __index__ dunder's return value the way CPython's
    PyNumber_Index does: it must be a real int, not a value merely
    coercible with int() (str/float/bool/...), which previously was
    silently accepted (e.g. "'a' * Obj()" with __index__ returning "3",
    or range(Obj()) with __index__ returning 3.7) instead of raising
    TypeError."""
    if not isinstance(r, int) or isinstance(r, bool):
        raise _type_error(f"__index__ returned non-int (type {_display_type_name(r)})")
    return r

def _set_attr_type_error(obj, name: str) -> "RuntimeErrorEL":
    return _attribute_error(
        f"'{_display_type_name(obj)}' object has no attribute '{name}' "
        "and no __dict__ for setting new attributes"
    )

def _attribute_error(msg: str) -> RuntimeErrorEL:
    """RuntimeErrorEL tagged so an EL `except AttributeError:` can match it."""
    err = RuntimeErrorEL(msg)
    err.el_pytype = AttributeError
    return err


def _is_attribute_error(exc: BaseException) -> bool:
    """True for a raw Python AttributeError or an EL RuntimeErrorEL tagged
    as AttributeError. Used to decide whether a failed __getattribute__ or
    property/descriptor lookup should fall back to __getattr__ (CPython
    only invokes __getattr__ for AttributeError, not other exceptions)."""
    if isinstance(exc, AttributeError):
        return True
    if isinstance(exc, RuntimeErrorEL):
        t = getattr(exc, 'el_pytype', None)
        return isinstance(t, type) and issubclass(t, AttributeError)
    return False

def _name_error(msg: str) -> RuntimeErrorEL:
    """RuntimeErrorEL tagged so an EL `except NameError:` can match it."""
    err = RuntimeErrorEL(msg)
    err.el_pytype = NameError
    return err

def _unbound_local_error(msg: str) -> RuntimeErrorEL:
    """RuntimeErrorEL tagged as UnboundLocalError (a NameError subclass),
    so both `except UnboundLocalError:` and `except NameError:` match."""
    err = RuntimeErrorEL(msg)
    err.el_pytype = UnboundLocalError
    return err

def _value_error(msg: str) -> RuntimeErrorEL:
    """RuntimeErrorEL tagged so an EL `except ValueError:` can match it."""
    err = RuntimeErrorEL(msg)
    err.el_pytype = ValueError
    return err


def _runtime_error(msg: str) -> RuntimeErrorEL:
    """RuntimeErrorEL tagged so an EL `except RuntimeError:` can match it."""
    err = RuntimeErrorEL(msg)
    err.el_pytype = RuntimeError
    return err


def _el_exc_name_matches(value, name):
    """True if an EL exception value (dict with '__type__' ExceptionClass)
    matches exception class `name` (through its base chain, the same
    cross-module-safe name matching the interpreter uses elsewhere)."""
    if not isinstance(value, dict) or '__type__' not in value:
        return False
    cur = value.get('__type__')
    while cur is not None:
        if getattr(cur, 'name', None) == name:
            return True
        cur = getattr(cur, 'base', None)
    return False


def _pep479_stopiteration_error(orig_value, msg):
    """Build the RuntimeError for a StopIteration escaping a generator
    frame (PEP 479), chaining the original StopIteration as cause/context
    like CPython does."""
    err = _runtime_error(msg)
    if isinstance(orig_value, BaseException):
        py_orig = orig_value
    else:
        py_orig = _py_exception_for_cause(orig_value)
    try:
        err.__cause__ = py_orig
    except Exception:
        pass
    try:
        err.__context__ = py_orig
    except Exception:
        pass
    return err


def _fixup_unhashable_elinstance_error(e: TypeError, offending: Any) -> TypeError:
    """CPython's own dict/set-literal construction raises a TypeError
    like "cannot use 'el.interpreter.ELInstance' as a set element
    (unhashable type: 'Point')" when hash() fails on an EL instance -
    the outer wrapper clause uses the real (internal) Python type's
    qualified name, since every EL instance is a plain ELInstance under
    the hood, leaking that implementation detail instead of the EL
    class name real Python would show for the user's own type."""
    if isinstance(offending, ELInstance) and 'el.interpreter.ELInstance' in str(e):
        return TypeError(str(e).replace('el.interpreter.ELInstance', offending.cls.name))
    return e


def _wrap_native_exc(e: BaseException) -> RuntimeErrorEL:
    """Wrap a raw Python exception raised from a native callable (e.g.
    int("abc") raising ValueError, or `raise NotImplementedError`) into a
    RuntimeErrorEL tagged with the original exception's type, so EL's
    `except ValueError:`/`except NotImplementedError:`/etc. can match it
    instead of only ever catching a generic/untyped error. Tags any
    BaseException subclass, not just a fixed whitelist of common ones."""
    err = RuntimeErrorEL(str(e))
    if isinstance(e, BaseException):
        err.el_pytype = type(e)
        # Keep the real exception object around too, for
        # _el_pytype_binding_value to prefer over reconstructing a new
        # one from just the message - some exception types (e.g.
        # json.JSONDecodeError) require more than a single message
        # argument to construct, so el_pytype(msg) would fail and
        # silently fall back to a bare string, losing type(e)/e.args.
        err._original_exception = e
    # Preserved separately from args[0] so a later _augment_error() call
    # (which rewrites args[0] into a full traceback dump, for top-level
    # error reporting) doesn't also corrupt what an `except X as e:`
    # handler along the way binds `e` to. KeyError is special: its own
    # __str__ already applies repr() to its single arg, so re-wrapping
    # that *string* as the reconstructed KeyError's arg (in
    # _el_pytype_binding_value) would repr it a second time - keep the
    # raw key itself instead, so reconstruction gets KeyError(key)
    # rather than KeyError(repr(key)).
    if isinstance(e, KeyError) and e.args:
        err._original_message = e.args[0]
    else:
        err._original_message = str(e)
    return err

class ELExceptionGroup(Exception):
    """EL implementation of ExceptionGroup — a container of multiple exceptions.

    Subclasses Exception (as real Python's ExceptionGroup does) so a
    plain `except Exception:`/`except BaseException:`/bare `except:`
    - not just `except*` - can catch one raised directly, matching
    real Python's own behavior.
    """
    def __init__(self, message: str, exceptions: list):
        super().__init__(message)
        self.message = message
        self.exceptions = list(exceptions)

    def __repr__(self):
        return f"ExceptionGroup({self.message!r}, {self.exceptions!r})"

    def __str__(self):
        return f"{self.message} ({len(self.exceptions)} sub-exception{'s' if len(self.exceptions) != 1 else ''})"

    def _matches(self, ex, condition) -> bool:
        # `condition` is a type, a tuple of types, or an EL-callable
        # predicate (real Python's ExceptionGroup.split()/subgroup()
        # accept all three forms).
        if isinstance(condition, tuple):
            return any(self._matches(ex, c) for c in condition)
        ex_type = _exc_type_of(ex)
        if isinstance(condition, type) and issubclass(condition, BaseException):
            if isinstance(ex, condition):
                return True
            return isinstance(ex_type, type) and issubclass(ex_type, condition)
        if isinstance(condition, ExceptionClass):
            return isinstance(ex_type, ExceptionClass) and ex_type.name == condition.name
        if isinstance(condition, ELClass):
            return _exc_matches_elclass(ex, condition)
        return False

    def subgroup(self, condition):
        matched = [ex for ex in self.exceptions if self._matches(ex, condition)]
        return ELExceptionGroup(self.message, matched) if matched else None

    def split(self, condition):
        matched = [ex for ex in self.exceptions if self._matches(ex, condition)]
        rest = [ex for ex in self.exceptions if not self._matches(ex, condition)]
        matched_group = ELExceptionGroup(self.message, matched) if matched else None
        rest_group = ELExceptionGroup(self.message, rest) if rest else None
        return (matched_group, rest_group)

    def derive(self, exceptions):
        return ELExceptionGroup(self.message, exceptions)

    def get_attr(self, name: str):
        if name == 'message':
            return self.message
        if name == 'exceptions':
            return self.exceptions
        raise RuntimeErrorEL(f"ExceptionGroup has no attribute '{name}'")

class UserExceptionEL(Exception):
    def __init__(self, value):
        self.value = value
        super().__init__(repr(value))


class _ExceptionValue:
    """Wrapper around an exception dict that provides .args, .__cause__,
    .__context__, .__suppress_context__, and proper str()/repr()/type()
    semantics matching real Python exception objects, while maintaining
    backward compatibility for existing code that uses `e` as a bare value.

    Real Python exceptions expose .args (tuple of all positional args),
    .__cause__ (chained exception from `raise X from Y`),
    .__context__ (implicit chaining), .__suppress_context__ (from
    `raise X from Y` with None cause), .__traceback__, and .__traceback_limit__.

    Before this wrapper, every `except X as e:` binding did
    `exc_obj.get('value')` returning a bare string/None, so `e.args`
    raised "'str' object has no attribute 'args'".
    """
    __slots__ = ('_exc_dict',)

    def __init__(self, exc_dict: dict):
        # Store the full dict including '__type__', 'value', 'args',
        # '__cause__', '__context__', '__suppress_context__'
        self._exc_dict = exc_dict

    @property
    def args(self) -> tuple:
        return self._exc_dict.get('args', ())

    @property
    def __cause__(self):
        return self._exc_dict.get('__cause__')

    @property
    def __context__(self):
        return self._exc_dict.get('__context__')

    @property
    def __suppress_context__(self):
        return self._exc_dict.get('__suppress_context__', False)

    @property
    def value(self):
        """Real Python's StopIteration exposes its argument as `.value`
        (None when no args, args[0] when several) - the way a generator's
        `return <value>` is retrieved via
        `except StopIteration as e: e.value`. EL raises StopIteration as
        an exception dict (ExceptionClass), so expose it here. Other
        exception types have no `.value` in real Python."""
        exc_type = self._exc_dict.get('__type__')
        is_stop = False
        if isinstance(exc_type, type):
            is_stop = issubclass(exc_type, StopIteration)
        else:
            cur = exc_type
            while cur is not None:
                if getattr(cur, 'name', None) == 'StopIteration':
                    is_stop = True
                    break
                cur = getattr(cur, 'base', None)
        if not is_stop:
            if isinstance(exc_type, type):
                tname = exc_type.__name__
            else:
                tname = getattr(exc_type, 'name', None) or str(exc_type)
            raise AttributeError(f"'{tname}' object has no attribute 'value'")
        args = self._exc_dict.get('args', ())
        return args[0] if args else None

    def __str__(self):
        # Real Python: str(e) returns args[0] when there's exactly one arg,
        # or '' when there are no args, or the whole args repr for multi-arg
        args = self._exc_dict.get('args', ())
        if len(args) == 1:
            return str(args[0])
        if len(args) == 0:
            return ''
        return str(args)

    def __repr__(self):
        # Real Python: repr(e) returns something like "ValueError('hello')"
        exc_type = self._exc_dict.get('__type__')
        type_name = exc_type.name if hasattr(exc_type, 'name') else str(exc_type)
        args = self._exc_dict.get('args', ())
        if len(args) == 1:
            return f"{type_name}({args[0]!r})"
        return f"{type_name}({', '.join(repr(a) for a in args)})"

    def __bool__(self):
        # For conditional: truthy if the bare value is truthy
        value = self._exc_dict.get('value')
        return bool(value)

    def __len__(self):
        return len(self._exc_dict.get('value', '') or '')

    def __eq__(self, other):
        if isinstance(other, _ExceptionValue):
            # Real Python exception objects (BaseException subclasses)
            # don't override __eq__, so two separately-raised exceptions
            # with equal args are NOT equal - only identity matches.
            # Comparing against a bare scalar (the `raise 5`/`raise
            # "string"` idiom) still falls through to value comparison
            # below, preserving that established behavior.
            return self is other
        return self._exc_dict.get('value') == other

    def __hash__(self):
        return object.__hash__(self)

    def __contains__(self, item):
        # Delegate `item in e` to the underlying value (e.g. substring
        # check on a string exception message: `"1" in e`)
        value = self._exc_dict.get('value')
        if value is not None:
            return item in value
        return False

    def __iter__(self):
        # Delegate iteration to the underlying value (e.g. iterating
        # over characters of a string exception message)
        value = self._exc_dict.get('value')
        if value is not None:
            return iter(value)
        return iter(())

    def __getattr__(self, name):
        # Fall back to the bare value for any other attribute access
        # (e.g. `e.startswith(...)` for a string exception value)
        value = self._exc_dict.get('value')
        if value is not None and hasattr(value, name):
            return getattr(value, name)
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")


def _exc_type_of(value):
    """Return the 'type' of a caught exception value, for passing to a
    context manager's __exit__/__aexit__ as its exc_type argument.

    Exception values come in two shapes: an ELInstance (user-defined
    exception classes), whose .cls is the type; or a dict {'__type__':
    ExceptionClass, 'value': ...} (builtin exceptions like ValueError,
    produced by ExceptionClass.__call__), whose '__type__' entry is the
    type.
    """
    if isinstance(value, ELInstance):
        return value.cls
    if isinstance(value, dict) and '__type__' in value:
        return value['__type__']
    # A value tagged with el_pytype (e.g. _GeneratorCloseSignal standing
    # in for GeneratorExit, which it can't literally subclass - see its
    # docstring) reports that Python type instead of its own internal
    # engine-fault class name, so __exit__ sees e.g. GeneratorExit rather
    # than _GeneratorCloseSignal. This is still the real Python type
    # object, not the EL-global ExceptionClass of the same name, so
    # `exc_type is GeneratorExit` from EL code won't match it - a lesser
    # version of the same known gap as other builtin-exception identity
    # mismatches.
    el_pytype = getattr(value, 'el_pytype', None)
    if isinstance(el_pytype, type):
        return el_pytype
    return type(value)


def _split_except_star_children(children, match_fn):
    """Recursively split exception-group children for `except*` matching.

    Mirrors CPython's BaseExceptionGroup.split: a nested group is split
    recursively by `match_fn` (a predicate on leaf exception values) and
    rebuilt with the same message for the matched and/or remaining parts,
    so `except* ValueError` also matches ValueErrors nested inside inner
    groups. Returns (matched_children, remaining_children)."""
    matched = []
    remaining = []
    for ex in children:
        if isinstance(ex, ELExceptionGroup):
            m, r = _split_except_star_children(list(ex.exceptions), match_fn)
            if m:
                matched.append(ELExceptionGroup(ex.message, m))
            if r:
                remaining.append(ELExceptionGroup(ex.message, r))
        elif BaseExceptionGroup and isinstance(ex, BaseExceptionGroup):
            sub = [ue.value if isinstance(ue, UserExceptionEL) else ue
                   for ue in ex.exceptions]
            m, r = _split_except_star_children(sub, match_fn)
            if m:
                matched.append(ELExceptionGroup(ex.message, m))
            if r:
                remaining.append(ELExceptionGroup(ex.message, r))
        elif match_fn(ex):
            matched.append(ex)
        else:
            remaining.append(ex)
    return matched, remaining


def _node_contains_await(node) -> bool:
    """True if any Await node appears anywhere inside this expression AST.
    Used to decide whether a plain (non-`async for`) comprehension must
    be evaluated through the await-aware path even though it isn't
    declared async - e.g. `[await f(x) for x in xs]`."""
    if isinstance(node, Await):
        return True
    if isinstance(node, (list, tuple)):
        return any(_node_contains_await(x) for x in node)
    if hasattr(node, '__dataclass_fields__'):
        for f in node.__dataclass_fields__:
            if _node_contains_await(getattr(node, f, None)):
                return True
    return False


def _el_pytype_binding_value(py_exc):
    """Compute what EL code should see as `e` in `except SomeError as e:`
    for a RuntimeErrorEL raised internally (undefined variable, bad
    attribute access, bad subscript, etc., tagged via el_pytype) - a
    real instance of that exception type when constructible, so
    type(e)/e.args/str(e) behave like a genuine exception object rather
    than a bare message string with no attributes at all."""
    _orig = getattr(py_exc, '_original_message', None)
    msg = _orig if _orig is not None else str(py_exc)
    el_pytype = getattr(py_exc, 'el_pytype', None)
    result = None
    if el_pytype is not None and isinstance(el_pytype, type) and issubclass(el_pytype, BaseException):
        # OSError (and its subclasses, e.g. FileNotFoundError) carry
        # extra state beyond the message - errno/strerror/filename/
        # filename2 - that a single-arg reconstruction from just the
        # message can't recover, so prefer the real original exception
        # object whenever one is available, rather than only falling
        # back to it when reconstruction raises outright.
        if issubclass(el_pytype, OSError):
            original = getattr(py_exc, '_original_exception', None)
            if original is not None:
                result = original
        if result is None:
            try:
                result = el_pytype(msg)
            except Exception:
                # el_pytype's constructor needs more than a single message
                # argument (e.g. json.JSONDecodeError(msg, doc, pos)) - fall
                # back to the real exception object itself when available,
                # rather than degrading all the way to a bare string.
                original = getattr(py_exc, '_original_exception', None)
                if original is not None:
                    result = original
    if result is None:
        result = msg
    # Carry implicit chaining context (PEP 3134) from the engine's
    # RuntimeErrorEL onto the reconstructed exception EL code actually
    # binds to `e` - otherwise `e.__context__` would needlessly be None
    # even though _attach_implicit_context recorded it on the RuntimeErrorEL.
    if isinstance(result, BaseException) and result is not py_exc:
        ctx = getattr(py_exc, '__context__', None)
        if ctx is not None and getattr(result, '__context__', None) is None:
            try:
                result.__context__ = ctx
            except Exception:
                pass
        cause = getattr(py_exc, '__cause__', None)
        if cause is not None and getattr(result, '__cause__', None) is None:
            try:
                result.__cause__ = cause
            except Exception:
                pass
    return result


def _el_visible_exception(active):
    """Map an interpreter-internal active exception to the exception value
    EL code would see: a RuntimeErrorEL tagged with `el_pytype` (e.g. the
    engine's 1/0 fault tagged ZeroDivisionError, or int('bad') tagged
    ValueError) becomes a real instance of that type, so
    `type(e.__context__).__name__` reads 'ZeroDivisionError'/'ValueError'
    rather than the internal 'RuntimeErrorEL'."""
    if isinstance(active, RuntimeErrorEL) and getattr(active, 'el_pytype', None) is not None:
        converted = _el_pytype_binding_value(active)
        if isinstance(converted, BaseException):
            return converted
    return active


def _exc_matches_elclass(exc_obj, cls) -> bool:
    """True if a caught exception value is an instance of the EL class
    `cls` (or an EL subclass of it). Exception values may be an
    ELInstance directly, or a dict {'__type__': BaseException, 'value':
    ELInstance} - produced when raising a plain EL class instance. Used
    by try/except matching so `except MyError:` tests the actual class
    instead of falling back to the unconditional legacy catch-all
    (which previously matched *any* exception type)."""
    inst = exc_obj
    if isinstance(exc_obj, dict) and '__type__' in exc_obj:
        inst = exc_obj.get('value')
    if not isinstance(inst, ELInstance):
        return False
    return any(c is cls for c in _c3_mro(inst.cls))


@dataclass
class ExceptionClass:
    name: str
    base: 'ExceptionClass | None' = None

    def __repr__(self):
        return f"<class '{self.name}'>"

    def __getattr__(self, name):
        # ExceptionClass stands in for a real Python exception class;
        # `type(e).__name__` (a common idiom for an exception's class
        # name) must yield 'ValueError' etc. like a real exception type
        # rather than raising "Left side of '.' must be...".
        if name in ('__name__', '__qualname__'):
            return self.name
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")

    def __call__(self, *args):
        # Real Python exceptions accept any number of positional args
        # (stored as .args, with str(e) showing args[0] when there's
        # exactly one) - this previously only accepted a single
        # `value` positional, so `ValueError("a", "b", 3)` crashed
        # outright with a TypeError instead of constructing the
        # exception. `.args`/multi-value str() itself remain a known,
        # deeper gap (EL's caught exception value is the bare message,
        # not an object exposing .args) - this only fixes construction
        # so multi-arg raises no longer crash; the first arg is kept
        # as the legacy single 'value' entry for display/str(e).
        value = args[0] if args else None
        return {'__type__': self, 'value': value, 'args': tuple(args)}

    def is_instance(self, obj):
        if isinstance(obj, dict) and '__type__' in obj:
            cur = obj['__type__']
            while cur is not None:
                # Match by name, not identity: builtin exception classes
                # (ValueError, TypeError, ...) are re-created per module
                # (each .el module executes with its own Interpreter/
                # globals), so an exception raised inside an imported
                # module's code has a *different* ExceptionClass object
                # for the same conceptual type than the one the caller's
                # `except ValueError:` resolves via its own globals.
                if cur is self or cur.name == self.name:
                    return True
                cur = cur.base
        # `Exception`/`BaseException` are meant to be catch-alls for
        # absolutely anything raiseable - including a real Python
        # exception instance (e.g. ELExceptionGroup, which is a real
        # Exception subclass) that was raised as itself rather than
        # wrapped in the dict shape above.
        if self.name in ('Exception', 'BaseException') and isinstance(obj, BaseException):
            return True
        return False


def _py_exception_for_cause(cause_val: Any) -> BaseException:
    """Best-effort conversion of an EL `raise ... from Y` cause value into
    a real Python BaseException.

    CPython requires a raised exception's __cause__ to be None or derive
    from BaseException. EL builtin exception classes produce plain dicts
    (ValueError('x') -> {'__type__': ...}) and an `except X as e:` handler
    binds the bare message value, so neither is a BaseException; assigning
    either directly to a real exception's __cause__ (e.g. TypeError raised
    by a builtin) would make Python raise its own TypeError instead of the
    intended exception.
    """
    if isinstance(cause_val, BaseException):
        return cause_val
    import builtins as _builtins
    if isinstance(cause_val, dict) and '__type__' in cause_val:
        t = cause_val.get('__type__')
        name = getattr(t, 'name', None) or getattr(t, '__name__', None)
        cls = getattr(_builtins, name, None) if isinstance(name, str) else None
        if not (isinstance(cls, type) and issubclass(cls, BaseException)):
            cls = Exception
        args = cause_val.get('args')
        if isinstance(args, tuple) and args:
            try:
                return cls(*args)
            except Exception:
                pass
        return cls(cause_val.get('value'))
    return Exception(cause_val)


def _add_target_names(target: Any, out: set) -> None:
    """Collect names bound by an assignment/unpacking target AST."""
    if target is None:
        return
    if isinstance(target, str):
        out.add(target)
        return
    if isinstance(target, (Var, VarPattern)):
        out.add(target.name)
        return
    if isinstance(target, (StarPattern, StarRestPattern)):
        # A starred target may itself be an attribute/subscript/tuple
        # target (`*b.x, y = ...`): StarPattern.target holds that Expr.
        star_tgt = getattr(target, 'target', None)
        if star_tgt is not None:
            _add_target_names(star_tgt, out)
        else:
            out.add(target.name)
        return
    if isinstance(target, (TupleLiteral, ListLiteral)):
        for el in target.elements:
            _add_target_names(el, out)
        return


def _collect_pattern_names(pat: Any, out: set) -> None:
    """Collect names a match-statement pattern can bind."""
    from .ast_nodes import AsPattern, ClassPattern
    if pat is None or isinstance(pat, (WildcardPattern, LiteralPattern)):
        return
    if isinstance(pat, (VarPattern, StarRestPattern)):
        out.add(pat.name)
        return
    if isinstance(pat, AsPattern):
        _collect_pattern_names(pat.pattern, out)
        out.add(pat.name)
        return
    if isinstance(pat, TuplePattern):
        for sub in pat.elements:
            _collect_pattern_names(sub, out)
        return
    if isinstance(pat, OrPattern):
        for sub in pat.options:
            _collect_pattern_names(sub, out)
        return
    if isinstance(pat, DictPattern):
        for _key, sub in pat.entries:
            _collect_pattern_names(sub, out)
        rest = getattr(pat, 'rest', None)
        if rest:
            out.add(rest)
        return
    if isinstance(pat, ClassPattern):
        for sub in pat.args:
            _collect_pattern_names(sub, out)
        for _k, sub in (getattr(pat, 'kwargs', None) or []):
            _collect_pattern_names(sub, out)
        return


def _function_scope_info(body: Block):
    """Static function-scope analysis, mirroring CPython's compile-time rules.

    Python decides at compile time which names are local to a function
    (any name bound anywhere in the body by assignment, for/with/except
    targets, import bindings, def/class names, match captures, `del`, or
    `:=`, excluding names declared `global`/`nonlocal`, and excluding
    nested function/class/lambda scopes). Reading a local before it has
    been bound raises UnboundLocalError instead of silently finding an
    enclosing variable of the same name.

    Returns (local_names, global_names, nonlocal_names) as frozensets.
    Cached on the Block itself so every bound copy of the same function
    shares one analysis.
    """
    cached = getattr(body, '_el_scope_info', None)
    if cached is not None:
        return cached
    local_names: set = set()
    global_names: set = set()
    nonlocal_names: set = set()

    def walk_nested(value: Any) -> None:
        if value is None:
            return
        if isinstance(value, Expr):
            walk_expr(value)
            return
        if isinstance(value, (list, tuple)):
            for v in value:
                walk_nested(v)
            return
        if isinstance(value, dict):
            for v in value.values():
                walk_nested(v)

    def walk_expr(expr: Any) -> None:
        if expr is None:
            return
        if isinstance(expr, AssignExpr):
            local_names.add(expr.name)
            walk_expr(expr.value)
            return
        if isinstance(expr, Lambda):
            # Nested scope: its body's bindings don't leak out. Default
            # expressions are evaluated in the enclosing scope.
            for d in (getattr(expr, '_default_exprs', None) or {}).values():
                walk_expr(d)
            return
        if is_dataclass(expr):
            for f in fields(expr):
                walk_nested(getattr(expr, f.name, None))

    def scan_block(block: Any) -> None:
        if block is None:
            return
        for st in (block.statements if isinstance(block, Block) else []):
            scan_stmt(st)

    def scan_stmt(stmt: Any) -> None:
        if stmt is None:
            return
        if isinstance(stmt, Block):
            scan_block(stmt)
            return
        if isinstance(stmt, FuncDef):
            local_names.add(stmt.name)
            for dec in (getattr(stmt, 'decorators', None) or []):
                walk_expr(dec)
            for d in (getattr(stmt, '_default_exprs', None) or {}).values():
                walk_expr(d)
            for a in (getattr(stmt, '_annotation_exprs', None) or {}).values():
                walk_expr(a)
            return
        if isinstance(stmt, ClassDef):
            local_names.add(stmt.name)
            for dec in (getattr(stmt, 'decorators', None) or []):
                walk_expr(dec)
            for kw in (getattr(stmt, 'class_kwargs', None) or {}).values():
                walk_expr(kw)
            return
        if isinstance(stmt, Assign):
            if '.' not in stmt.name:
                local_names.add(stmt.name)
            walk_expr(stmt.value)
            return
        if isinstance(stmt, AttrAssign):
            walk_expr(stmt.obj)
            walk_expr(stmt.value)
            return
        if isinstance(stmt, IndexAssign):
            walk_expr(stmt.sequence)
            walk_expr(stmt.index)
            walk_expr(stmt.value)
            return
        if isinstance(stmt, DestructureAssign):
            local_names.update(stmt.names)
            walk_expr(stmt.value)
            return
        if isinstance(stmt, DestructureAssignNested):
            _add_target_names(stmt.pattern, local_names)
            walk_expr(stmt.pattern)
            walk_expr(stmt.value)
            return
        if isinstance(stmt, AnnAssign):
            local_names.add(stmt.name)
            walk_expr(stmt.annotation)
            walk_expr(stmt.value)
            return
        if isinstance(stmt, If):
            walk_expr(stmt.cond)
            scan_block(stmt.then_branch)
            for cond, block in (stmt.elifs or []):
                walk_expr(cond)
                scan_block(block)
            scan_block(stmt.else_branch)
            return
        if isinstance(stmt, While):
            walk_expr(stmt.cond)
            scan_block(stmt.body)
            scan_block(stmt.else_body)
            return
        if isinstance(stmt, For):
            _add_target_names(stmt.var, local_names)
            walk_expr(stmt.iterable)
            scan_block(stmt.body)
            scan_block(stmt.else_body)
            return
        if isinstance(stmt, With):
            _add_target_names(stmt.var, local_names)
            walk_expr(stmt.expr)
            scan_block(stmt.body)
            return
        if isinstance(stmt, TryExcept):
            scan_block(stmt.try_block)
            for handler in (stmt.handlers or []):
                _type_name, var_name, block = handler
                if var_name:
                    local_names.add(var_name)
                scan_block(block)
            for handler in (getattr(stmt, 'except_star_handlers', None) or []):
                _type_name, var_name, block = handler
                if var_name:
                    local_names.add(var_name)
                scan_block(block)
            scan_block(stmt.else_block)
            scan_block(stmt.finally_block)
            return
        if isinstance(stmt, ImportStmt):
            alias = getattr(stmt, 'alias', None)
            if alias:
                local_names.add(alias)
            else:
                local_names.add(stmt.name.split('.')[0])
            return
        if isinstance(stmt, FromImportStmt):
            for orig, alias in (stmt.names or []):
                if orig != '*':
                    local_names.add(alias)
            return
        if isinstance(stmt, GlobalStmt):
            global_names.update(stmt.names)
            return
        if isinstance(stmt, NonlocalStmt):
            nonlocal_names.update(stmt.names)
            return
        if isinstance(stmt, DelStmt):
            if isinstance(stmt.target, Var):
                local_names.add(stmt.target.name)
            walk_expr(stmt.target)
            return
        if isinstance(stmt, Match):
            walk_expr(stmt.expr)
            for case in stmt.cases:
                _collect_pattern_names(case.pattern, local_names)
                walk_expr(getattr(case, 'guard', None))
                scan_block(getattr(case, 'body', None))
            return
        if isinstance(stmt, ExprStmt):
            walk_expr(stmt.expr)
            return
        if isinstance(stmt, Return):
            walk_expr(stmt.value)
            return
        if isinstance(stmt, RaiseStmt):
            walk_expr(stmt.expr)
            walk_expr(getattr(stmt, 'cause', None))
            return
        if isinstance(stmt, AssertStmt):
            walk_expr(stmt.expr)
            walk_expr(getattr(stmt, 'message', None))
            return
        # Pass/Break/Continue and any other leaf statements bind nothing.

    scan_block(body)
    local_names -= global_names | nonlocal_names
    info = (frozenset(local_names), frozenset(global_names), frozenset(nonlocal_names))
    try:
        setattr(body, '_el_scope_info', info)
    except Exception:
        pass
    return info


def _setup_function_env(local_env: "Env", body: Block) -> None:
    """Attach static local/global/nonlocal declarations to a call Env."""
    locals_, globals_, nonlocals_ = _function_scope_info(body)
    local_env._local_names.update(locals_)
    local_env._global_names.update(globals_)
    local_env._nonlocal_names.update(nonlocals_)


_CLASS_CELL_UNSET = object()


def _bind_class_cell(local_env: "Env", closure: "Env") -> None:
    """Inject CPython's implicit ``__class__`` closure cell into a call env.

    A function (or lambda / generator) defined in a class body closes over
    the class being defined, so ``__class__`` resolves to that class inside
    its body - including nested functions, lambdas, and comprehensions
    inside methods.  The class body itself does not see ``__class__`` (the
    cell is only filled once the class object exists), and names declared
    global/nonlocal or assigned locally in the function body are left
    alone, matching CPython's scoping.
    """
    if closure is None:
        return
    if ('__class__' in local_env._local_names
            or '__class__' in local_env._global_names
            or '__class__' in local_env._nonlocal_names):
        return
    env: Optional["Env"] = closure
    while env is not None and env.is_block_scope:
        env = env.parent
    if env is None or not env.is_class_scope:
        return
    cell = getattr(env, '_class_cell', None)
    if cell is not None and cell[0] is not _CLASS_CELL_UNSET:
        local_env.define('__class__', cell[0])


class _NameOverrideMixin:
    """Gives EL callable objects (Function/AsyncFunction/GeneratorFunction/
    AsyncGeneratorFunction) a real Python __name__ property, aliasing
    .name by default but overridable via plain attribute assignment
    (e.g. Python's functools.update_wrapper/wraps does
    `wrapper.__name__ = wrapped.__name__` through real Python attribute
    machinery - without this, that silently no-ops since getattr(wrapped,
    "__name__") itself would raise AttributeError on a plain dataclass,
    which update_wrapper swallows)."""

    @property
    def __name__(self):
        override = self.__dict__.get('_name_override', None)
        return override if override is not None else self.name

    @__name__.setter
    def __name__(self, value):
        self.__dict__['_name_override'] = value


class _CodeProxy:
    """Minimal stand-in for a Python CodeType, exposing only the fields
    EL's `fn.__code__` actually supports. Not a real CodeType - just
    enough for introspection idioms like `fn.__code__.co_argcount`."""

    def __init__(self, co_argcount: int):
        self.co_argcount = co_argcount

    def __repr__(self):
        return f"<code object, co_argcount={self.co_argcount}>"


def _code_proxy_for(fn: Any) -> "_CodeProxy":
    total_params = len(getattr(fn, 'params', []) or [])
    kwonly_count = getattr(fn, 'kwonly_count', 0)
    return _CodeProxy(total_params - kwonly_count)


@dataclass
class Function(_NameOverrideMixin):
    name: str
    params: List[str]
    body: Block
    closure: "Env"

    def __repr__(self):
        bound_self = getattr(self, '_bound_self', None)
        if bound_self is not None:
            bound_class = getattr(self, '_bound_class', None)
            cls_name = getattr(bound_class, 'name', None) if bound_class is not None else None
            cls_name = cls_name or (type(bound_self).__name__)
            return (f"<bound method {cls_name}.{self.name or '<lambda>'} "
                    f"of {bound_self!r}>")
        bound_class_only = getattr(self, '_bound_class_only', None)
        if bound_class_only is not None:
            cls_name = getattr(bound_class_only, 'name', None) or getattr(bound_class_only, '__name__', None)
            return (f"<bound method {cls_name}.{self.name or '<lambda>'} "
                    f"of {bound_class_only!r}>")
        return f"<function {self.name or '<lambda>'} at 0x{id(self):012x}>"

    def __call__(self, interp: "Interpreter", args: List[Any]):
        # If this is a bound method, we'll inject 'self' into the local env,
        # not into the positional arguments. Methods in EL don't declare 'self'.
        # For classmethods, inject 'cls' instead.
        # Retrieve default expression ASTs stored on the underlying FuncDef instance (monkey-patched in parser)
        # We attach them onto the Function wrapper likewise when function object is created.
        defaults = getattr(self, "_default_exprs", {})  # param -> already-evaluated value
        # Get keyword arguments passed via _pending_kw_values
        kw_values = getattr(self, '_pending_kw_values', {})
        if hasattr(self, '_pending_kw_values'):
            delattr(self, '_pending_kw_values')
        # Defaults were evaluated once, at def time (see FuncDef/Lambda handling).
        total_params = len(self.params)
        provided = len(args)
        vararg_name = getattr(self, 'vararg', None)
        kwvar_name = getattr(self, 'kwvar', None)
        # Parameters after a bare '*' are keyword-only: they can never be
        # filled positionally, even if enough positional args were given.
        # (A vararg always forbids a trailing bare '*' at parse time, so
        # kwonly_count is 0 whenever vararg_name is set - this never
        # shrinks max_positional below total_params in that case.)
        kwonly_count = getattr(self, 'kwonly_count', 0)
        max_positional = total_params - kwonly_count
        if vararg_name is None and provided > max_positional:
            raise _type_error(
                f"{self.name}() takes {max_positional} positional argument(s) but {provided} were given"
            )
        filled: Dict[str, Any] = {}
        for i, name in enumerate(self.params):
            if i < provided and i < max_positional:
                filled[name] = args[i]
            elif name in kw_values:
                # Use keyword argument value
                filled[name] = kw_values.pop(name)
            else:
                if name in defaults:
                    filled[name] = defaults[name]
                else:
                    raise _type_error(f"Missing required argument '{name}' for {self.name}")
        if vararg_name:
            if provided > max_positional:
                filled[vararg_name] = tuple(args[max_positional:])
            else:
                filled[vararg_name] = ()
        if kwvar_name:
            # kwvar filled later in call site after keyword resolution
            filled[kwvar_name] = getattr(self, '_pending_kw_capture', {})
            if hasattr(self, '_pending_kw_capture'):
                delattr(self, '_pending_kw_capture')
        local = Env(parent=self.closure)
        _setup_function_env(local, self.body)
        _bind_class_cell(local, self.closure)
        # Inject implicit 'cls' for class methods
        if hasattr(self, '_bound_class_only'):
            bound_class = getattr(self, '_bound_class_only')
            local.define('cls', bound_class)
            # Provide the defining class for this classmethod binding to
            # support super() inside a classmethod.
            if hasattr(self, '_bound_class'):
                local.define('__bound_class__', getattr(self, '_bound_class'))
        # Inject implicit 'self' for bound instance methods
        elif hasattr(self, '_bound_self'):
            bound_self_obj = getattr(self, '_bound_self')
            local.define('self', bound_self_obj)
            # Provide the owning class for this method binding to support super()
            if hasattr(self, '_bound_class'):
                local.define('__bound_class__', getattr(self, '_bound_class'))
            # Preserve any outer 'self' (e.g., tests may stash values there) under a hidden name
            # Search up the closure chain for an existing 'self' binding
            env_cursor = self.closure
            while env_cursor is not None:
                if 'self' in env_cursor.values:
                    outer_self_val = env_cursor.values['self']
                    local.define('__outer_self__', outer_self_val)
                    break
                env_cursor = env_cursor.parent
        for k, v in filled.items():
            local.define(k, v)
        try:
            interp.exec_block(self.body, local)
        except ReturnSignal as r:
            return r.value
        return None


@dataclass
class AsyncFunction(_NameOverrideMixin):
    """Async function that returns a coroutine when called"""
    name: str
    params: List[str]
    body: Block
    closure: "Env"

    def __repr__(self):
        bound_self = getattr(self, '_bound_self', None)
        if bound_self is not None:
            bound_class = getattr(self, '_bound_class', None)
            cls_name = getattr(bound_class, 'name', None) if bound_class is not None else None
            cls_name = cls_name or (type(bound_self).__name__)
            return (f"<bound method {cls_name}.{self.name or '<lambda>'} "
                    f"of {bound_self!r}>")
        bound_class_only = getattr(self, '_bound_class_only', None)
        if bound_class_only is not None:
            cls_name = getattr(bound_class_only, 'name', None) or getattr(bound_class_only, '__name__', None)
            return (f"<bound method {cls_name}.{self.name or '<lambda>'} "
                    f"of {bound_class_only!r}>")
        return f"<function {self.name or '<lambda>'} at 0x{id(self):012x}>"

    def __call__(self, interp: "Interpreter", args: List[Any]):
        """Returns a coroutine object that can be awaited"""
        # Create the coroutine that will execute the async function body
        async def _async_wrapper():
            # Prepare local environment just like sync functions
            defaults = getattr(self, "_default_exprs", {})
            # Get keyword arguments passed via _pending_kw_values
            kw_values = getattr(self, '_pending_kw_values', {})
            if hasattr(self, '_pending_kw_values'):
                delattr(self, '_pending_kw_values')
            total_params = len(self.params)
            provided = len(args)
            vararg_name = getattr(self, 'vararg', None)
            kwvar_name = getattr(self, 'kwvar', None)
            if vararg_name is None and provided > total_params:
                raise RuntimeErrorEL(f"{self.name} expects at most {total_params} args, got {provided}")
            filled: Dict[str, Any] = {}
            for i, name in enumerate(self.params):
                if i < provided:
                    filled[name] = args[i]
                elif name in kw_values:
                    # Use keyword argument value
                    filled[name] = kw_values.pop(name)
                else:
                    if name in defaults:
                        filled[name] = defaults[name]
                    else:
                        raise _type_error(f"Missing required argument '{name}' for {self.name}")
            if vararg_name:
                if provided > total_params:
                    filled[vararg_name] = tuple(args[total_params:])
                else:
                    filled[vararg_name] = ()
            if kwvar_name:
                filled[kwvar_name] = getattr(self, '_pending_kw_capture', {})
                if hasattr(self, '_pending_kw_capture'):
                    delattr(self, '_pending_kw_capture')

            local = Env(parent=self.closure)
            _setup_function_env(local, self.body)
            _bind_class_cell(local, self.closure)
            # Support bound class methods
            if hasattr(self, '_bound_class_only'):
                bound_class = getattr(self, '_bound_class_only')
                local.define('cls', bound_class)
                if hasattr(self, '_bound_class'):
                    local.define('__bound_class__', getattr(self, '_bound_class'))
            # Support bound instance methods
            elif hasattr(self, '_bound_self'):
                bound_self_obj = getattr(self, '_bound_self')
                local.define('self', bound_self_obj)
                if hasattr(self, '_bound_class'):
                    local.define('__bound_class__', getattr(self, '_bound_class'))
                env_cursor = self.closure
                while env_cursor is not None:
                    if 'self' in env_cursor.values:
                        outer_self_val = env_cursor.values['self']
                        local.define('__outer_self__', outer_self_val)
                        break
                    env_cursor = env_cursor.parent
            for k, v in filled.items():
                local.define(k, v)

            try:
                # Execute async block
                await interp.exec_block_async(self.body, local)
            except ReturnSignal as r:
                return r.value
            return None

        return _async_wrapper()


class YieldSignal(Exception):
    """Signal to yield a value from a generator"""
    def __init__(self, value: Any):
        self.value = value


class _GeneratorCloseSignal(Exception):
    """Internal control-flow signal raised inside a Generator's worker
    thread when close() is called, so any try/finally in the generator
    body still runs (mirrors Python's GeneratorExit) before the thread
    unwinds. Deliberately subclasses plain Exception (not the real
    GeneratorExit, a BaseException) so it still passes through EL's own
    `except Exception as py_exc:` dispatch wrapper around every try
    statement - genuinely subclassing GeneratorExit would make this
    signal skip that wrapper entirely (matching real Python, where
    `except Exception:` never catches GeneratorExit), so instead it's
    tagged with el_pytype, the same bridge RuntimeErrorEL already uses
    to stand in for a Python exception type it can't literally be an
    instance of."""
    el_pytype = GeneratorExit


class AsyncGeneratorFunction(_NameOverrideMixin):
    """Callable that returns an async generator when called (like async def with yield)"""
    name: str
    params: List[str]
    body: Block
    closure: "Env"
    _default_exprs: Optional[List[Expr]]
    vararg: Optional[str]
    kwvar: Optional[str]

    def __call__(self, interp: "Interpreter", args: List[Any]):
        """Returns an AsyncGenerator object that can be iterated with async for"""
        gen = AsyncGenerator(self.name, self.params, self.body, self.closure, interp, args)
        # Copy over any function attributes (mirroring GeneratorFunction),
        # including method-binding markers and keyword-only/positional-only
        # counts - previously only _default_exprs/vararg/kwvar were copied,
        # so async generator methods lost 'self' and keyword-only/vararg
        # binding was incomplete.
        for attr_name in ("_default_exprs", "vararg", "kwvar",
                          "kwonly_count", "posonly_count", "__doc__",
                          "_bound_self", "_bound_class", "_bound_class_only"):
            if hasattr(self, attr_name):
                setattr(gen, attr_name, getattr(self, attr_name))
        if hasattr(self, "_pending_kw_values"):
            setattr(gen, "_pending_kw_values", self._pending_kw_values)
            delattr(self, "_pending_kw_values")
        if hasattr(self, "_pending_kw_capture"):
            setattr(gen, "_pending_kw_capture", self._pending_kw_capture)
            delattr(self, "_pending_kw_capture")
        return gen


class AsyncGenerator:
    """Async generator created by async def with yield"""
    def __init__(self, name: str, params: List[str], body: Block, closure: "Env", interp: "Interpreter", args: List[Any]):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure
        self.interp = interp
        self.args = args
        self._python_gen = None  # The underlying Python async generator

    def _create_python_generator(self):
        """Create a Python async generator that executes the body"""
        async def _generator_impl():
            # Prepare local environment (argument binding mirrors
            # Generator._ensure_started so kwargs, keyword-only params,
            # **kwargs and positional-only checks behave the same as for
            # sync generators / plain functions).
            defaults = getattr(self, "_default_exprs", {})
            total_params = len(self.params)
            provided = len(self.args)
            vararg_name = getattr(self, 'vararg', None)
            kwvar_name = getattr(self, 'kwvar', None)
            kwonly_count = getattr(self, 'kwonly_count', 0)
            max_positional = total_params - kwonly_count

            if vararg_name is None and provided > max_positional:
                raise _type_error(
                    f"{self.name}() takes {max_positional} positional argument(s) "
                    f"but {provided} were given"
                )

            kw_values = getattr(self, '_pending_kw_values', {})
            if hasattr(self, '_pending_kw_values'):
                delattr(self, '_pending_kw_values')

            filled: Dict[str, Any] = {}
            for i, name in enumerate(self.params):
                if i < provided and i < max_positional:
                    filled[name] = self.args[i]
                elif name in kw_values:
                    filled[name] = kw_values.pop(name)
                else:
                    if name in defaults:
                        filled[name] = defaults[name]
                    else:
                        raise _type_error(f"Missing required argument '{name}' for {self.name}")

            if vararg_name:
                if provided > max_positional:
                    filled[vararg_name] = tuple(self.args[max_positional:])
                else:
                    filled[vararg_name] = ()

            if kwvar_name:
                filled[kwvar_name] = getattr(self, '_pending_kw_capture', {})
                if hasattr(self, '_pending_kw_capture'):
                    delattr(self, '_pending_kw_capture')

            local_env = Env(parent=self.closure)
            _setup_function_env(local_env, self.body)
            _bind_class_cell(local_env, self.closure)
            # Inject bound method receiver exactly like Function/Generator:
            # classmethod-bound functions get 'cls', instance-bound methods
            # get 'self' (previously async generator methods never had
            # 'self' defined at all).
            if hasattr(self, '_bound_class_only'):
                local_env.define('cls', getattr(self, '_bound_class_only'))
                if hasattr(self, '_bound_class'):
                    local_env.define('__bound_class__', getattr(self, '_bound_class'))
            elif hasattr(self, '_bound_self'):
                local_env.define('self', getattr(self, '_bound_self'))
                if hasattr(self, '_bound_class'):
                    local_env.define('__bound_class__', getattr(self, '_bound_class'))
            for k, v in filled.items():
                local_env.define(k, v)

            # Collect all yields by executing the body with yield collection enabled
            yields = []

            # Store yields in interpreter temporarily
            old_yields = getattr(self.interp, '_generator_yields', None)
            self.interp._generator_yields = yields

            saved_env = self.interp.env
            self.interp.env = local_env
            try:
                await self.interp.exec_block_async(self.body, local_env)
            except ReturnSignal:
                pass
            except UserExceptionEL as ue:
                # PEP 479 equivalent for async generators.
                if _el_exc_name_matches(ue.value, 'StopIteration'):
                    raise _pep479_stopiteration_error(ue.value, "async generator raised StopIteration")
                if _el_exc_name_matches(ue.value, 'StopAsyncIteration'):
                    raise _pep479_stopiteration_error(ue.value, "async generator raised StopAsyncIteration")
                raise
            except StopIteration as si:
                raise _pep479_stopiteration_error(si, "async generator raised StopIteration")
            except StopAsyncIteration as sai:
                raise _pep479_stopiteration_error(sai, "async generator raised StopAsyncIteration")
            finally:
                self.interp.env = saved_env
                self.interp._generator_yields = old_yields

            # Yield all collected values
            for value in yields:
                yield value

        return _generator_impl()

    def __aiter__(self):
        """Return self for async iteration"""
        return self

    async def __anext__(self):
        """Get next value from async generator"""
        if self._python_gen is None:
            self._python_gen = self._create_python_generator()

        return await self._python_gen.__anext__()

    async def aclose(self):
        """Close the async generator, matching real Python's
        AsyncGenerator.aclose() - previously missing entirely, so
        `await some_async_gen.aclose()` crashed with an unrelated
        'Left side of '.' must be...' attribute error."""
        if self._python_gen is None:
            self._python_gen = self._create_python_generator()
        await self._python_gen.aclose()

    async def asend(self, value=None):
        if self._python_gen is None:
            self._python_gen = self._create_python_generator()
        return await self._python_gen.asend(value)

    async def athrow(self, exc_type, exc_val=None, exc_tb=None):
        if self._python_gen is None:
            self._python_gen = self._create_python_generator()
        if exc_val is not None:
            return await self._python_gen.athrow(exc_type, exc_val, exc_tb)
        return await self._python_gen.athrow(exc_type)


class GeneratorFunction(_NameOverrideMixin):
    """Callable that returns a generator when called (like def with yield)"""
    name: str
    params: List[str]
    body: Block
    closure: "Env"
    _default_exprs: Optional[List[Expr]]
    vararg: Optional[str]
    kwvar: Optional[str]

    def __call__(self, interp: "Interpreter", args: List[Any]):
        """Returns a Generator object that can be iterated with for"""
        gen = Generator(self.name, self.params, self.body, self.closure, interp, args)
        # Copy over any function attributes (including classmethod binding
        # markers, so bound classmethod generators define 'cls').
        for attr_name in ("_default_exprs", "vararg", "kwvar",
                          "kwonly_count", "posonly_count", "__doc__",
                          "_bound_self", "_bound_class", "_bound_class_only"):
            if hasattr(self, attr_name):
                setattr(gen, attr_name, getattr(self, attr_name))
        if hasattr(self, "_pending_kw_values"):
            setattr(gen, "_pending_kw_values", self._pending_kw_values)
            delattr(self, "_pending_kw_values")
        if hasattr(self, "_pending_kw_capture"):
            setattr(gen, "_pending_kw_capture", self._pending_kw_capture)
            delattr(self, "_pending_kw_capture")
        return gen


class Generator:
    """Synchronous generator created by def with yield.

    Runs the function body on a background thread and rendezvous with the
    consumer (main thread) via two single-slot queues, one per direction,
    so execution genuinely suspends at each `yield` instead of running the
    whole body eagerly to completion up front (which made infinite
    generators hang forever and made send()/close()/throw() impossible,
    since there was no real suspension point to resume from). The two
    threads never run concurrently - each blocks on the other's queue
    except for the brief moment of handing off, so sharing the single
    Interpreter instance across threads is safe as long as every handoff
    saves/restores interp.env and interp._gen_channel around it.
    """
    def __init__(self, name: str, params: List[str], body: Block, closure: "Env", interp: "Interpreter", args: List[Any]):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure
        self.interp = interp
        self.args = args
        self._thread: Optional[threading.Thread] = None
        self._local_env: Optional["Env"] = None
        self._to_gen: "queue.Queue" = queue.Queue(maxsize=1)
        self._from_gen: "queue.Queue" = queue.Queue(maxsize=1)
        self._finished = False
        self._exhausted = False  # kept for any external code checking this

    def __repr__(self):
        return f"<generator object {self.name or '<genexpr>'} at {hex(id(self))}>"

    def _ensure_started(self):
        if self._thread is not None:
            return

        local_env = Env(self.closure)
        _setup_function_env(local_env, self.body)
        _bind_class_cell(local_env, self.closure)
        defaults = getattr(self, "_default_exprs", {})  # param -> already-evaluated value
        total_params = len(self.params)
        provided = len(self.args)
        vararg_name = getattr(self, 'vararg', None)
        kwvar_name = getattr(self, 'kwvar', None)
        kwonly_count = getattr(self, 'kwonly_count', 0)
        max_positional = total_params - kwonly_count

        if vararg_name is None and provided > max_positional:
            raise _type_error(
                f"{self.name}() takes {max_positional} positional argument(s) "
                f"but {provided} were given"
            )

        kw_values = getattr(self, '_pending_kw_values', {})
        if hasattr(self, '_pending_kw_values'):
            delattr(self, '_pending_kw_values')

        filled: Dict[str, Any] = {}
        for i, name in enumerate(self.params):
            if i < provided and i < max_positional:
                filled[name] = self.args[i]
            elif name in kw_values:
                filled[name] = kw_values.pop(name)
            else:
                if name in defaults:
                    filled[name] = defaults[name]
                else:
                    raise _type_error(f"Missing required argument '{name}' for {self.name}")

        if vararg_name:
            if provided > max_positional:
                filled[vararg_name] = tuple(self.args[max_positional:])
            else:
                filled[vararg_name] = ()

        if kwvar_name:
            filled[kwvar_name] = getattr(self, '_pending_kw_capture', {})
            if hasattr(self, '_pending_kw_capture'):
                delattr(self, '_pending_kw_capture')

        for k, v in filled.items():
            local_env.define(k, v)

        # Inject implicit receiver for a generator method bound to an
        # instance (e.g. `def __iter__(): yield self.val`) or a classmethod
        # (e.g. `@classmethod def gen(): yield cls.val`), mirroring
        # Function.__call__'s binding.
        if hasattr(self, '_bound_class_only'):
            local_env.define('cls', getattr(self, '_bound_class_only'))
            if hasattr(self, '_bound_class'):
                local_env.define('__bound_class__', getattr(self, '_bound_class'))
        elif hasattr(self, '_bound_self'):
            local_env.define('self', getattr(self, '_bound_self'))
            if hasattr(self, '_bound_class'):
                local_env.define('__bound_class__', getattr(self, '_bound_class'))

        self._local_env = local_env

        def run():
            # Block until the consumer's first _resume() call has captured
            # its own saved_env/saved_channel and handed off control - only
            # then is it safe for this thread to start touching the shared
            # interp.env/_gen_channel state. Starting the thread must not,
            # by itself, race with the main thread's state capture.
            self._to_gen.get()
            self.interp.env = local_env
            self.interp._gen_channel = self
            try:
                self.interp.exec_block(self.body, local_env)
                result = ('return', None)
            except ReturnSignal as r:
                result = ('return', r.value)
            except _GeneratorCloseSignal:
                result = ('return', None)
            except BaseException as e:
                # PEP 479: a StopIteration escaping a generator frame is
                # converted into RuntimeError('generator raised
                # StopIteration') rather than looking like normal
                # exhaustion to the consumer.
                si_orig = None
                if isinstance(e, StopIteration):
                    si_orig = e
                elif isinstance(e, UserExceptionEL) and _el_exc_name_matches(e.value, 'StopIteration'):
                    si_orig = e.value
                if si_orig is not None:
                    e = _pep479_stopiteration_error(si_orig, "generator raised StopIteration")
                result = ('exception', e)
            self._from_gen.put(result)

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()

    def _do_yield(self, interp: "Interpreter", value: Any) -> Any:
        """Called from the generator's own worker thread (via the Yield/
        YieldFrom expression handler) to hand a value to the consumer and
        block until resumed."""
        # Capture whatever scope was active at the exact point of this
        # yield (e.g. a for-loop's per-iteration env, nested arbitrarily
        # deep) - not just the generator's own top-level local_env -
        # so code after the yield in the same statement block can still
        # see its own local bindings once resumed.
        own_env = interp.env
        self._from_gen.put(('yield', value))
        cmd, payload = self._to_gen.get()
        # Re-establish our own execution context after waking up, since
        # the consumer thread's _resume() restored its own env/channel
        # while we were blocked.
        interp.env = own_env
        interp._gen_channel = self
        if cmd == 'throw':
            raise payload
        if cmd == 'close':
            raise _GeneratorCloseSignal()
        return payload

    def _resume(self, command: tuple) -> Any:
        if self._finished:
            raise StopIteration
        self._ensure_started()
        saved_env = self.interp.env
        saved_channel = getattr(self.interp, '_gen_channel', None)
        self._to_gen.put(command)
        kind, payload = self._from_gen.get()
        self.interp.env = saved_env
        self.interp._gen_channel = saved_channel
        if kind == 'yield':
            return payload
        self._finished = True
        self._exhausted = True
        if kind == 'return':
            raise StopIteration(payload)
        raise payload  # the generator body raised; propagate as-is

    def __iter__(self):
        """Return self for iteration"""
        return self

    def __next__(self):
        """Get next value from generator"""
        return self._resume(('next', None))

    def send(self, value: Any = None):
        if self._thread is None and value is not None:
            raise TypeError("can't send non-None value to a just-started generator")
        return self._resume(('send', value))

    def throw(self, exc_type: Any, exc_val: Any = None, exc_tb: Any = None):
        if isinstance(exc_type, ExceptionClass):
            # An EL exception class (ValueError, a user-defined exception,
            # etc.) - instantiate and wrap it exactly as a `raise` statement
            # would, so `except ValueError:` inside the generator matches it.
            exc = UserExceptionEL(exc_type(exc_val))
        elif isinstance(exc_type, dict) and isinstance(exc_type.get('__type__'), ExceptionClass):
            # Already-instantiated EL exception value, e.g. ValueError("msg")
            exc = UserExceptionEL(exc_type)
        elif isinstance(exc_type, BaseException):
            exc = exc_type
        elif isinstance(exc_type, type) and issubclass(exc_type, BaseException):
            exc = exc_type(exc_val) if exc_val is not None else exc_type()
        else:
            exc = RuntimeErrorEL(str(exc_val) if exc_val is not None else str(exc_type))
        if self._thread is None or self._finished:
            self._finished = True
            raise exc
        return self._resume(('throw', exc))

    def close(self):
        if self._thread is None or self._finished:
            self._finished = True
            return None
        try:
            self._resume(('close', None))
        except StopIteration:
            pass
        else:
            # The generator yielded in response to GeneratorExit instead
            # of exiting - CPython raises RuntimeError('generator ignored
            # GeneratorExit') and treats the generator as closed (a
            # later next() raises StopIteration).
            self._finished = True
            try:
                self._to_gen.put_nowait(('close', None))
            except Exception:
                pass
            raise _runtime_error("generator ignored GeneratorExit")
        self._finished = True
        return None


def _c3_mro(cls: 'ELClass') -> List['ELClass']:
    """Compute C3 linearization MRO for an ELClass."""
    if not cls.extra_bases:
        # Fast path: single or no inheritance
        result = [cls]
        b = cls.base
        while b is not None:
            result.append(b)
            b = b.base
        return result
    bases = [cls.base] + cls.extra_bases if cls.base else cls.extra_bases
    seqs = [_c3_mro(b) for b in bases] + [list(bases)]
    result = [cls]
    while True:
        seqs = [s for s in seqs if s]
        if not seqs:
            break
        for seq in seqs:
            candidate = seq[0]
            # candidate is good if it doesn't appear in any tail
            if not any(candidate in s[1:] for s in seqs):
                result.append(candidate)
                for s in seqs:
                    if s and s[0] is candidate:
                        s.pop(0)
                break
        else:
            # CPython raises TypeError with the names of the conflicting
            # base classes (the blocked merge heads), e.g. "Cannot create
            # a consistent method resolution order (MRO) for bases A, B".
            stuck = []
            for seq in seqs:
                if seq and seq[0] not in stuck:
                    stuck.append(seq[0])
            names = ", ".join(str(getattr(b, 'name', b)) for b in stuck)
            raise _type_error(
                "Cannot create a consistent method resolution order (MRO) for bases " + names
            )
    return result


@dataclass
class ELClass:
    name: str
    base: 'ELClass | None'
    attrs: Dict[str, Any]
    extra_bases: 'List[ELClass]' = field(default_factory=list)

    def __repr__(self):
        return f"<class '{self.name}'>"

    def __call__(self, interp: "Interpreter", args: List[Any], kwargs: Optional[Dict[str, Any]] = None):
        # Constructor protocol: __new__ (if defined) creates the instance,
        # then __init__ (if defined) initializes it - matching Python,
        # e.g. for a singleton pattern that returns an existing instance.
        instance = None
        new_fn = None
        new_origin: Optional['ELClass'] = None
        for cur in _c3_mro(self):
            if '__new__' in cur.attrs:
                new_fn = cur.attrs['__new__']
                new_origin = cur
                break
        if isinstance(new_fn, Function):
            bound_new = Function(new_fn.name, new_fn.params, new_fn.body, new_fn.closure)
            for attr_name in ("_default_exprs", "vararg", "kwvar", "kwonly_count", "__doc__"):
                if hasattr(new_fn, attr_name):
                    setattr(bound_new, attr_name, getattr(new_fn, attr_name))
            setattr(bound_new, '_bound_class_only', self)
            # The class that actually *defines* __new__ (not necessarily
            # self, the class being constructed) - so a bare super() call
            # inside __new__ resumes the MRO search just past the class
            # that defines __new__, matching __init__'s own origin
            # tracking just below. Previously this was wrongly set to
            # `self`, so `super().__new__(cls)` resumed the search right
            # after the *constructed* class instead, re-finding (and
            # re-invoking) the same __new__ a second time whenever it was
            # inherited rather than defined directly on the class being
            # constructed.
            setattr(bound_new, '_bound_class', new_origin)
            if kwargs:
                kw_values = dict(kwargs)
                # A __new__(*args, **kwargs)-style signature must get
                # its **kwargs forwarded too, matching __init__'s own
                # handling just below - previously only kw_values
                # matching a named parameter ever reached __new__, so
                # any keyword arg captured only by a kwvar (no fixed
                # params at all, e.g. `def __new__(*args, **kwargs):`)
                # was silently dropped.
                if getattr(bound_new, 'kwvar', None):
                    kwvar_items = {k: kw_values.pop(k) for k in list(kw_values.keys()) if k not in bound_new.params}
                    if kwvar_items:
                        setattr(bound_new, '_pending_kw_capture', kwvar_items)
                setattr(bound_new, '_pending_kw_values', kw_values)
            instance = bound_new(interp, list(args))
        if instance is None:
            instance = ELInstance(self)
        if isinstance(instance, ELInstance) and not hasattr(instance, '_interp'):
            instance._interp = interp
        # Python only calls __init__ when __new__ actually returned an
        # instance of the class being constructed (or a subclass) -
        # e.g. a factory whose __new__ returns an unrelated object's
        # own __init__ must not be re-run with the wrong arguments.
        instance_is_self_type = (
            isinstance(instance, ELInstance)
            and any(c is self for c in _c3_mro(instance.cls))
        )
        # __init__ is looked up on the *actual* returned instance's class
        # (real Python's `type(obj).__init__`), not the originally
        # invoked class - a factory __new__ that returns a more specific
        # subclass instance (e.g. Factory("a") returning a SubA) must run
        # SubA's own __init__, not Factory's (which may not even define
        # one), matching real Python's `type(obj).__init__(obj, ...)`.
        init = None
        init_origin: Optional['ELClass'] = None
        init_lookup_cls = instance.cls if isinstance(instance, ELInstance) else self
        for cur in _c3_mro(init_lookup_cls):
            if '__init__' in cur.attrs:
                init = cur.attrs['__init__']
                init_origin = cur
                break
        if isinstance(init, Function) and instance_is_self_type:
            # Bind 'self', tracking which class in the MRO actually defines
            # __init__ (not necessarily `self`/the class being constructed)
            # so a bare super() inside __init__ can find the next class up.
            bound = bind_function(init, instance, init_origin)
            bound_name = init.name or '__init__'
            call_line = 0
            interp.call_stack.append((bound_name, call_line, interp.current_file_name))
            try:
                if kwargs:
                    kw_values = dict(kwargs)
                    if getattr(bound, 'kwvar', None):
                        kwvar_items = {k: kw_values.pop(k) for k in list(kw_values.keys()) if k not in bound.params}
                        if kwvar_items:
                            setattr(bound, '_pending_kw_capture', kwvar_items)
                    setattr(bound, '_pending_kw_values', kw_values)
                init_result = bound(interp, args)
                # __init__ must return None, exactly like real Python
                # (`return 5` inside __init__ raises TypeError, not a
                # silently-discarded value) - previously any returned
                # value was just ignored outright. Function.__call__
                # already catches the body's ReturnSignal internally
                # and returns its value directly (it never propagates
                # out here as an exception).
                if init_result is not None:
                    raise _type_error(
                        f"__init__() should return None, not '{_display_type_name(init_result)}'"
                    )
            finally:
                interp.call_stack.pop()
        return instance

    def get_attr(self, name: str):
        if name == '__name__':
            return self.name
        if name == '__qualname__' and '__qualname__' not in self.attrs:
            return self.name
        if name == '__module__' and '__module__' not in self.attrs:
            return '__main__'
        if name == '__mro__':
            mro = _c3_mro(self)
            # Every class implicitly ends in `object` in real Python's
            # MRO (even single/no-inheritance chains) - EL's `object`
            # global is a plain dict sentinel, not an ELClass, so
            # _c3_mro() (used internally for method/attribute lookup)
            # never includes it; append it only here, for display.
            from .builtins import _OBJECT_BASE_SENTINEL as _obj_sentinel
            if _obj_sentinel is not None:
                mro = mro + [_obj_sentinel]
            return tuple(mro)
        if name == '__bases__':
            bases = ([self.base] if self.base is not None else []) + list(getattr(self, 'extra_bases', []))
            if not bases:
                # A class with no explicit base still implicitly derives
                # from `object` (matching real Python's `class A: pass`
                # -> A.__bases__ == (object,)), rather than an empty
                # tuple - EL's `object` global is a plain dict, not an
                # ELClass, so it's never actually stored as .base itself.
                from .builtins import _OBJECT_BASE_SENTINEL as _obj_sentinel
                bases = [_obj_sentinel] if _obj_sentinel is not None else []
            return tuple(bases)
        if name == '__dict__':
            return self.attrs

        # Look up the attribute value using MRO (handles multiple inheritance)
        val = _MISSING
        for cls in _c3_mro(self):
            if name in cls.attrs:
                val = cls.attrs[name]
                break

        if val is _MISSING:
            if name == '__new__':
                # object.__new__(cls) is always reachable as a class
                # attribute, even when no class in the MRO defines its
                # own __new__ (real Python: `SomeClass.__new__` falls
                # back to the inherited builtin) - previously only
                # ELSuper's own fallback (for a bare `super().__new__
                # (cls)` call) provided this, so accessing __new__
                # directly as `SomeClass.__new__` on a class with no
                # custom __new__ anywhere in its MRO raised a bogus
                # AttributeError instead.
                return BuiltinFunction('__new__', lambda interp, args, kwargs=None: ELInstance(args[0]))
            if name == '__init__':
                # Likewise, object.__init__(self) is always reachable
                # and is a no-op accepting any arguments (matching
                # ELSuper's own existing __init__ fallback).
                return BuiltinFunction('__init__', lambda interp, args, kwargs=None: None)
            if name == '__init_subclass__':
                return BuiltinFunction('__init_subclass__', lambda interp, args, kwargs=None: None)
            if name == '__repr__':
                # object.__repr__(self) -> "<Cls object at 0x...>", the
                # same default ELInstance.__repr__ already produces when
                # no class defines its own.
                def _default_repr(interp, args, kwargs=None):
                    inst = args[0]
                    cls_name = inst.cls.name if isinstance(inst, ELInstance) else type(inst).__name__
                    return f"<{cls_name} object at {hex(id(inst))}>"
                return BuiltinFunction('__repr__', _default_repr)
            if name == '__str__':
                # object.__str__(self) delegates to __repr__ by default.
                def _default_str(interp, args, kwargs=None):
                    inst = args[0]
                    cls_name = inst.cls.name if isinstance(inst, ELInstance) else type(inst).__name__
                    return f"<{cls_name} object at {hex(id(inst))}>"
                return BuiltinFunction('__str__', _default_str)
            if name == '__eq__':
                # object.__eq__(self, other) -> identity comparison,
                # returning NotImplemented (not False) when unequal, so
                # the other operand still gets a chance via __eq__/__req__.
                def _default_eq(interp, args, kwargs=None):
                    a, b = args[0], args[1]
                    return True if a is b else NotImplemented
                return BuiltinFunction('__eq__', _default_eq)
            if name == '__hash__':
                # object.__hash__(self) -> identity-based hash.
                return BuiltinFunction('__hash__', lambda interp, args, kwargs=None: id(args[0]))
            if name == '__ne__':
                # object.__ne__(self, other) -> the logical inverse of
                # __eq__, falling back to identity comparison the same
                # way __eq__ does when no class defines its own __eq__.
                def _default_ne(interp, args, kwargs=None):
                    a, b = args[0], args[1]
                    return False if a is b else NotImplemented
                return BuiltinFunction('__ne__', _default_ne)
            # Note: __lt__/__le__/__gt__/__ge__ deliberately do NOT get a
            # similar object-level fallback here, even though real
            # Python's object provides one (always NotImplemented) -
            # pure_stdlib's functools.total_ordering() (see
            # el/pure_stdlib/functools.el) detects which ordering dunder
            # a class already defines via hasattr(cls, "__lt__") etc.,
            # and would see every class as already defining all four,
            # breaking it. Real CPython's own total_ordering avoids this
            # by comparing identity against object's own slot, which EL
            # doesn't model here.
            raise _attribute_error(f"Attribute '{name}' not found on class '{self.name}'")

        # Handle descriptors when accessed on class
        # Always bind to self (the class being accessed), not the defining class
        from .builtins import PropertyDescriptor, StaticMethodDescriptor, ClassMethodDescriptor
        if isinstance(val, StaticMethodDescriptor):
            # Static methods: return unwrapped function
            return val.func
        if name == '__new__' and isinstance(val, Function):
            # __new__ is implicitly classmethod-like (its receiver is
            # `cls`, never `self`), matching ELClass.__call__'s own
            # constructor-protocol binding - but __new__ is just a plain
            # Function attribute, not wrapped in ClassMethodDescriptor,
            # so accessing it directly (e.g. `cls.__new__(cls)`, the
            # standard way to allocate an instance without running
            # __init__) previously fell through to the generic
            # unbound-Function return below, leaving `cls` undefined
            # inside its body - breaking any `super()` call there with
            # "super() called outside of a method".
            bound = _clone_callable_fn(val)
            setattr(bound, '_bound_class_only', self)
            setattr(bound, '_bound_class', cls)
            return bound
        if isinstance(val, ClassMethodDescriptor):
            # Class methods: bind to the class being accessed (self), not the class where defined
            if val.func is None:
                raise RuntimeErrorEL(f"classmethod '{name}' has no function")
            if isinstance(val.func, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)):
                bound = _clone_callable_fn(val.func)
            else:
                return val.func
            setattr(bound, '_bound_class_only', self)  # Bind to the accessing class
            setattr(bound, '_bound_class', cls)  # Defining class, for super() inside the classmethod
            return bound
        if isinstance(val, PropertyDescriptor):
            # Properties: accessing on class returns the descriptor itself
            # (This is Python's behavior - you can access the property object on the class)
            return val
        # Generic descriptor protocol: a class attribute that is itself a
        # plain ELInstance defining __get__ is invoked even at class-level
        # access (`Owner.d`, not just `instance.d`) - matching real
        # Python's `Desc.__get__(None, owner)` - previously only
        # PropertyDescriptor got this treatment, so a hand-written
        # descriptor class returned its own raw, uninvoked instance
        # instead of whatever its __get__ computes for obj=None.
        if isinstance(val, ELInstance):
            interp = getattr(val, '_interp', None)
            if interp is not None:
                get_fn = None
                try:
                    get_fn = val.get_attr('__get__', _type_only=True)
                except RuntimeErrorEL:
                    get_fn = None
                if get_fn is not None:
                    return get_fn(interp, [None, self])
        return val

    def _get_raw_attr(self, name: str):
        """Get raw attribute value without descriptor processing, searching MRO."""
        for cls in _c3_mro(self):
            if name in cls.attrs:
                return cls.attrs[name]
        return None


    def set_attr(self, name: str, value: Any):
        self.attrs[name] = value


@dataclass
class _PropertyAccessor:
    """Internal marker for property descriptor access that needs getter invocation."""
    prop: Any  # PropertyDescriptor
    instance: Any  # ELInstance
    owner_class: Any  # ELClass


def _is_stop_async_iteration(exc_obj) -> bool:
    """True if a UserExceptionEL value represents StopAsyncIteration
    (by name, the same cross-module-safe way StopIteration is matched)."""
    return (isinstance(exc_obj, dict) and
            getattr(exc_obj.get('__type__'), 'name', None) == 'StopAsyncIteration')


class _ELAsyncIteratorAdapter:
    """Wraps an ELInstance async iterator (one with an EL-level
    __anext__ method) so it exposes a real Python __aiter__/__anext__ -
    letting all the `hasattr(x, '__anext__')` / `await x.__anext__()`
    call sites for `async for` keep working unchanged regardless of
    whether the async iterator is a native Python one or an EL object."""

    def __init__(self, el_iter: "ELInstance", interp: "Interpreter"):
        self._el_iter = el_iter
        self._interp = interp

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            next_method = self._el_iter.get_attr('__anext__', _type_only=True)
        except RuntimeErrorEL:
            raise TypeError("EL async iterator has no __anext__ method")
        try:
            if isinstance(next_method, AsyncFunction):
                return await next_method(self._interp, [])
            if isinstance(next_method, (Function, BuiltinFunction)):
                r = next_method(self._interp, [])
            elif callable(next_method):
                r = next_method()
            else:
                raise TypeError("EL async iterator's __anext__ is not callable")
            if iscoroutine(r) or hasattr(r, '__await__'):
                return await r
            return r
        except UserExceptionEL as ue:
            if _is_stop_async_iteration(ue.value):
                raise StopAsyncIteration
            raise
        except StopAsyncIteration:
            raise


def _resolve_aiter(interp: "Interpreter", obj):
    """Resolve __aiter__ for obj, dispatching through EL's own method
    lookup (get_attr) for ELInstance/ELClass rather than relying on
    native Python hasattr/getattr - those never see EL-level methods,
    since an ELInstance carries no actual Python __aiter__ attribute
    itself. Returns the async iterator (wrapped in an adapter exposing
    real __anext__ if it's itself an ELInstance), or None if
    unsupported."""
    if isinstance(obj, (ELInstance, ELClass)):
        try:
            if isinstance(obj, ELInstance):
                fn = obj.get_attr('__aiter__', _type_only=True)
            else:
                fn = obj.get_attr('__aiter__')
        except RuntimeErrorEL:
            return None
        if isinstance(fn, AsyncFunction):
            raise RuntimeErrorEL("__aiter__ must not be a coroutine function (should be a regular method returning an async iterator)")
        elif isinstance(fn, (Function, BuiltinFunction)):
            result = fn(interp, [])
        elif callable(fn):
            result = fn()
        else:
            return None
        if isinstance(result, ELInstance):
            return _ELAsyncIteratorAdapter(result, interp)
        return result
    if hasattr(obj, '__aiter__'):
        return cast(Any, obj).__aiter__()
    return None


@dataclass(eq=False)
class ELInstance:
    cls: ELClass
    fields: Dict[str, Any] | None = None

    def __getattr__(self, name: str):
        # Lets native Python machinery that uses the plain `getattr()`
        # protocol (e.g. str.format()'s "{0.attr}" field access, or any
        # other FFI code introspecting an ELInstance the normal Python
        # way) see EL-level attributes, which normally live in
        # self.fields/the class MRO and are reached via get_attr()
        # directly from eval_expr rather than through Python's attribute
        # protocol. Only called by Python when its own normal lookup
        # (dataclass fields, methods defined on this class) already
        # failed, so this can't recurse into itself for `self.cls`/
        # `self.fields` or similar real attributes.
        try:
            return self.get_attr(name)
        except RuntimeErrorEL as e:
            raise AttributeError(str(e)) from e

    def __post_init__(self):
        if self.fields is None:
            self.fields = {}

    def __eq__(self, other):
        # Dispatch to the EL-defined __eq__ regardless of `other`'s type -
        # not just when `other` is another ELInstance - so that Python's
        # own reflected-comparison fallback (e.g. `5 == instance`, where
        # int.__eq__(5, instance) returns NotImplemented and Python then
        # tries instance.__eq__(5)) actually reaches the user's __eq__
        # with the raw non-ELInstance value, instead of silently falling
        # back to identity comparison.
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__eq__', [other])
            if r is not _MISSING and r is not NotImplemented:
                return bool(r)
        return self is other

    def _dispatch_cmp(self, other, name):
        interp = getattr(self, '_interp', None)
        if interp is None or not isinstance(other, ELInstance):
            return NotImplemented
        r = interp._try_dunder(self, name, [other])
        if r is not _MISSING and r is not NotImplemented:
            return r
        return NotImplemented

    def __lt__(self, other):
        # Lets native Python APIs (list.sort(), min(), max(), sorted())
        # that compare ELInstance objects with plain `<` work without a
        # key= function, as long as the class defines __lt__ in EL.
        r = self._dispatch_cmp(other, '__lt__')
        return r if r is not NotImplemented else NotImplemented

    def __le__(self, other):
        r = self._dispatch_cmp(other, '__le__')
        if r is not NotImplemented:
            return r
        lt = self._dispatch_cmp(other, '__lt__')
        if lt is not NotImplemented:
            return bool(lt) or self == other
        return NotImplemented

    def __gt__(self, other):
        r = self._dispatch_cmp(other, '__gt__')
        if r is not NotImplemented:
            return r
        lt = self._dispatch_cmp(other, '__lt__')
        if lt is not NotImplemented:
            return not bool(lt) and self != other
        return NotImplemented

    def __ge__(self, other):
        r = self._dispatch_cmp(other, '__ge__')
        if r is not NotImplemented:
            return r
        lt = self._dispatch_cmp(other, '__lt__')
        if lt is not NotImplemented:
            return not bool(lt)
        return NotImplemented

    def __hash__(self):
        interp = getattr(self, '_interp', None)
        if interp is not None:
            # `__hash__ = null` (Python's own `__hash__ = None` idiom
            # for marking a class unhashable, e.g. after defining
            # __eq__ without __hash__) gets a dedicated, real-Python-
            # matching message ("unhashable type: 'X'") - generic dunder
            # dispatch below would instead try to *call* None and raise
            # the less specific "'NoneType' object is not callable"
            # (which is what real Python raises for any *other* dunder
            # set to None, like `__repr__ = None` - __hash__ is the one
            # CPython's hash() builtin special-cases).
            try:
                raw = self.get_attr('__hash__', _type_only=True)
            except RuntimeErrorEL:
                raw = _MISSING
            if raw is None:
                raise TypeError(f"unhashable type: '{self.cls.name}'")
            r = interp._try_dunder(self, '__hash__', [])
            if r is not _MISSING:
                # Real Python's hash(obj) returns exactly what a custom
                # __hash__ returns when it's already an int (no further
                # mixing) - re-hashing it here (as `hash(r)` used to)
                # silently corrupted any __hash__ implementation that
                # itself returns a hash() result, e.g. `return
                # hash(self.value)`, since hash(int) isn't the identity
                # function for large-magnitude ints in CPython.
                # A non-int __hash__ result is a TypeError in CPython,
                # not something to fall back to hash(r) (which hashed
                # the returned object itself, e.g. a str, instead of
                # rejecting it).
                if not isinstance(r, int):
                    raise TypeError("__hash__ method should return an integer")
                return r
        return id(self)

    def __repr__(self):
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__repr__', [])
            if r is not _MISSING:
                if not isinstance(r, str):
                    raise TypeError(f"__repr__ returned non-string (type {_display_type_name(r)})")
                return r
            r = interp._try_dunder(self, '__str__', [])
            if r is not _MISSING:
                if not isinstance(r, str):
                    raise TypeError(f"__str__ returned non-string (type {_display_type_name(r)})")
                return r
        return f"<{self.cls.name} object at {hex(id(self))}>"

    def __str__(self):
        # Prefer the EL __str__ dunder (falling back to __repr__), so
        # native Python str() - used by "%s" % obj, str.format(), etc. -
        # matches EL's own str() builtin instead of always preferring
        # __repr__. (Previously __str__ was aliased to __repr__, which
        # tries __repr__ first.)
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__str__', [])
            if r is not _MISSING:
                if not isinstance(r, str):
                    raise TypeError(f"__str__ returned non-string (type {_display_type_name(r)})")
                return r
            r = interp._try_dunder(self, '__repr__', [])
            if r is not _MISSING:
                if not isinstance(r, str):
                    raise TypeError(f"__repr__ returned non-string (type {_display_type_name(r)})")
                return r
        return f"<{self.cls.name} object at {hex(id(self))}>"

    def __int__(self):
        # Bridge EL numeric dunders for native Python conversions (e.g.
        # "%d" % obj uses PyNumber_Long), mirroring the existing
        # __repr__/__format__ bridges. Python tries __int__, then
        # __index__, then __trunc__.
        interp = getattr(self, '_interp', None)
        if interp is not None:
            for dunder in ('__int__', '__index__', '__trunc__'):
                r = interp._try_dunder(self, dunder, [])
                if r is not _MISSING:
                    return r
        raise TypeError(
            f"int() argument must be a string, a bytes-like object or a real number, not '{self.cls.name}'"
        )

    def __float__(self):
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__float__', [])
            if r is not _MISSING:
                return r
        raise TypeError(f"float() argument must be a string or a real number, not '{self.cls.name}'")

    def __index__(self):
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__index__', [])
            if r is not _MISSING:
                return r
        raise TypeError(f"'{self.cls.name}' object cannot be interpreted as an integer")

    def __format__(self, format_spec):
        # Bridges to EL's own __format__ dunder (already used by
        # f-strings via a separate, hand-rolled dispatch path in
        # eval_expr's FString handling) so real Python format machinery
        # - str.format(), the format() builtin, "{}".format(x), etc. -
        # also sees it, instead of falling through to object.__format__
        # (which rejects any non-empty format_spec outright).
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__format__', [format_spec])
            if r is not _MISSING:
                if not isinstance(r, str):
                    raise TypeError(f"__format__ must return a str, not {_display_type_name(r)}")
                return r
        if format_spec:
            raise TypeError(f"unsupported format string passed to {self.cls.name}.__format__")
        return str(self)

    def __getitem__(self, key):
        # Bridges to EL's own __getitem__ dunder so real Python
        # machinery that subscripts an ELInstance directly (e.g.
        # str.format_map(mapping) doing mapping[key] internally) works,
        # instead of raising "'ELInstance' object is not subscriptable"
        # - the normal EL `obj[key]` syntax already dispatches via
        # eval_expr's own Binary 'index' handling and never goes
        # through this, so it's only reached from native Python code.
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__getitem__', [key])
            if r is not _MISSING:
                return r
        raise TypeError(f"'{self.cls.name}' object is not subscriptable")

    def __setitem__(self, key, value):
        # Bridges to EL's own __setitem__, mirroring __getitem__ above,
        # for real Python machinery that assigns into an ELInstance via
        # the native subscript-assignment protocol directly (e.g.
        # operator.setitem(obj, key, value)).
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__setitem__', [key, value])
            if r is not _MISSING:
                return None
        raise TypeError(f"'{self.cls.name}' object does not support item assignment")

    def __delitem__(self, key):
        # Bridges to EL's own __delitem__, mirroring __getitem__ above.
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__delitem__', [key])
            if r is not _MISSING:
                return None
        raise TypeError(f"'{self.cls.name}' object doesn't support item deletion")

    def __iter__(self):
        # Bridges to EL's own __iter__ (or __getitem__-based fallback
        # iteration) so real Python machinery that iterates an
        # ELInstance directly via the native iterator protocol (e.g.
        # dict.update(obj), which checks for .keys() then falls back to
        # PySequence/iterator access rather than going through any FFI
        # stdlib wrapper's own argument conversion) works, instead of
        # eventually hitting "object is not subscriptable" or "object
        # is not iterable" even when the EL class defines __iter__.
        interp = getattr(self, '_interp', None)
        if interp is not None:
            try:
                return iter(interp._to_iterable(self))
            except RuntimeErrorEL:
                pass
        raise TypeError(f"'{self.cls.name}' object is not iterable")

    def __len__(self):
        # Bridges to EL's own __len__ dunder, mirroring __getitem__/
        # __iter__ above, for real Python machinery that calls len()
        # on an ELInstance directly (e.g. bisect.bisect_right's own
        # `hi = len(a)`) rather than going through EL's own len()
        # builtin (which already does this via _try_dunder).
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__len__', [])
            if r is not _MISSING:
                return r
        raise TypeError(f"object of type '{self.cls.name}' has no len()")

    def __contains__(self, item):
        # Bridges to EL's own __contains__ so real Python machinery
        # that performs a native `in` check on an ELInstance directly
        # (e.g. operator.contains(obj, x), or any FFI stdlib function
        # doing `x in obj` internally) reaches it, instead of silently
        # falling back to Python's default __iter__-based membership
        # test over this same bridge's own iteration (which still
        # works, but bypasses a custom __contains__ with different
        # semantics than a plain scan, e.g. a set-like class with O(1)
        # membership).
        interp = getattr(self, '_interp', None)
        if interp is not None:
            r = interp._try_dunder(self, '__contains__', [item])
            if r is not _MISSING:
                return bool(r)
        return any(item == x for x in self)

    def __bool__(self):
        # Bridges to EL's own __bool__ (falling back to __len__, then
        # True) so real Python machinery that checks truthiness on a
        # raw ELInstance via the native protocol (e.g.
        # operator.truth(obj)) works, instead of defaulting to Python's
        # object.__bool__ (always True) or, worse, being flattened to
        # a field dict first (whose own truthiness has nothing to do
        # with the EL class's __bool__).
        interp = getattr(self, '_interp', None)
        if interp is not None:
            return interp.truthy(self)
        return True

    def __deepcopy__(self, memo):
        import copy as _copy
        new = ELInstance.__new__(ELInstance)
        memo[id(self)] = new
        new.cls = self.cls  # share the class object, like Python does
        new.fields = _copy.deepcopy(self.fields, memo)
        if hasattr(self, '_interp'):
            new._interp = self._interp  # share the live interpreter reference
        return new

    def get_attr(self, name: str, _type_only: bool = False):
        if name == '__class__':
            return self.cls
        if name == '__dict__':
            if self._has_slots_without_dict():
                raise AttributeError(
                    f"'{self.cls.name}' object has no attribute '__dict__'"
                )
            return self.fields if self.fields is not None else {}

        # Import descriptor types
        from .builtins import PropertyDescriptor, StaticMethodDescriptor, ClassMethodDescriptor

        # Resolution over MRO (C3) to retain origin class for super()
        origin: Optional[ELClass] = None
        val: Any = None
        for cur in _c3_mro(self.cls):
            if name in cur.attrs:
                val = cur.attrs[name]
                origin = cur
                break

        # Generic descriptor protocol: a plain ELInstance used as a class
        # attribute and whose class defines __get__ is a descriptor (e.g.
        # a hand-written Django/SQLAlchemy-style field descriptor, not
        # one of EL's own built-in descriptor wrappers above). Data
        # descriptors (those that also define __set__) take priority
        # over the instance's own __dict__; non-data descriptors are
        # only consulted when the instance doesn't already have the
        # attribute - matching Python's own attribute lookup order.
        if origin is not None and isinstance(val, ELInstance):
            try:
                get_fn = val.get_attr('__get__', _type_only=True)
            except RuntimeErrorEL:
                get_fn = None
            if get_fn is not None:
                try:
                    val.get_attr('__set__', _type_only=True)
                    is_data_descriptor = True
                except RuntimeErrorEL:
                    is_data_descriptor = False
                if is_data_descriptor or _type_only or not (self.fields and name in self.fields):
                    interp = getattr(self, '_interp', None) or getattr(val, '_interp', None)
                    return get_fn(interp, [self, self.cls])

        # First check instance fields for data (non-descriptor) attributes.
        # Special method lookup (_type_only) mirrors CPython by consulting
        # only the type's MRO, never the instance's __dict__.
        if not _type_only and self.fields and name in self.fields:
            return self.fields[name]

        if origin is None:
            raise _attribute_error(f"Attribute '{name}' not found on instance of '{self.cls.name}'")

        # Handle descriptors
        # Property descriptor - return a wrapper that will be invoked by the attribute access handler
        if isinstance(val, PropertyDescriptor):
            # Return a special marker object that carries the property and instance
            return _PropertyAccessor(val, self, origin)

        # StaticMethod descriptor - return unwrapped function
        if isinstance(val, StaticMethodDescriptor):
            return val.func

        # ClassMethod descriptor - return function bound to class
        if isinstance(val, ClassMethodDescriptor):
            if isinstance(val.func, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)):
                # Bind to the class instead of instance, preserving the
                # function's concrete kind (plain/async/generator/async-
                # generator) and metadata.
                bound = _clone_callable_fn(val.func)
                # Instead of _bound_self (instance), use _bound_class for class methods
                setattr(bound, '_bound_class_only', self.cls)  # Pass class as first arg
                setattr(bound, '_bound_class', origin)  # Defining class, for super() inside the classmethod
                return bound
            else:
                return val.func

        # Regular method binding
        if isinstance(val, Function):
            return bind_function(val, self, origin)
        if isinstance(val, AsyncFunction):
            return bind_async_function(val, self, origin)
        if isinstance(val, (GeneratorFunction, AsyncGeneratorFunction)):
            # Generator/async-generator methods (def __iter__(): yield ...)
            # need the same self-binding as plain methods; previously
            # they were returned completely unbound, so `self` was
            # undefined inside the generator body.
            bound = _clone_callable_fn(val)
            setattr(bound, '_bound_self', self)
            setattr(bound, '_bound_class', origin)
            return bound
        return val

    def set_attr(self, name: str, value: Any):
        if name == '__class__':
            # Reassigning __class__ actually changes the instance's
            # class (Python's dynamic class-switching feature) -
            # previously this just stored a plain field named
            # '__class__', leaving the instance's real .cls (and so
            # every method lookup/type()/isinstance() check) unchanged.
            if not isinstance(value, ELClass):
                raise _type_error("__class__ must be set to a class")
            self.cls = value
            return
        interp = getattr(self, '_interp', None)
        if interp is not None and name not in ('__class__', '__dict__'):
            r = interp._try_dunder(self, '__setattr__', [name, value])
            if r is not _MISSING:
                return
        # Generic descriptor protocol: a class attribute that is itself a
        # plain ELInstance defining __set__ (a data descriptor)
        # intercepts assignment instead of writing into this instance's
        # own __dict__ - see the matching check in get_attr.
        for cur in _c3_mro(self.cls):
            if name in cur.attrs:
                class_val = cur.attrs[name]
                if isinstance(class_val, ELInstance):
                    try:
                        set_fn = class_val.get_attr('__set__', _type_only=True)
                    except RuntimeErrorEL:
                        set_fn = None
                    if set_fn is not None:
                        set_interp = interp or getattr(class_val, '_interp', None)
                        set_fn(set_interp, [self, value])
                        return
                break
        if self.fields is None:
            self.fields = {}
        if name not in self.fields:
            self._check_slots(name)
        self.fields[name] = value

    def _slots_declared(self):
        """Returns the set of slot names declared across the MRO, or None
        if slot restriction doesn't apply - either no class in the MRO
        declares __slots__, one opts back into a free-form __dict__ (via
        a '__dict__' entry), or (matching real Python) *any* class in the
        MRO doesn't declare __slots__ at all, which gives every instance
        an implicit __dict__ that the whole hierarchy can use - a single
        non-__slots__ ancestor (or the leaf class itself) means arbitrary
        attributes are allowed, even if other classes in the chain do
        declare __slots__. Previously a class without its own __slots__
        was simply skipped while still accumulating names from the rest
        of the MRO, wrongly keeping the restriction active."""
        declared = None  # None = no __slots__ found anywhere in the MRO
        for cur in _c3_mro(self.cls):
            raw = cur.attrs.get('__slots__')
            if raw is None:
                return None  # this class provides an implicit __dict__
            if isinstance(raw, str):
                names = [raw]
            else:
                try:
                    names = list(raw)
                except TypeError:
                    return None
            if '__dict__' in names:
                return None  # this class opts back into free-form attributes
            if declared is None:
                declared = set()
            declared.update(names)
        return declared

    def _has_slots_without_dict(self) -> bool:
        return self._slots_declared() is not None

    def _check_slots(self, name: str):
        """Enforce __slots__: if any class in the MRO declares __slots__
        (and none of them opts back into a free-form __dict__), assigning
        an attribute not named there must raise AttributeError, exactly
        like real Python - previously __slots__ was accepted as a no-op
        class attribute and never actually restricted instance attrs."""
        declared = self._slots_declared()
        if declared is not None and name not in declared:
            raise AttributeError(
                f"'{self.cls.name}' object has no attribute '{name}' and no __dict__ for setting new attributes"
            )


_FUNCTION_COPY_ATTRS = (
    "_default_exprs", "vararg", "kwvar", "kwonly_count", "posonly_count", "__doc__",
)


def _clone_callable_fn(fn: Any) -> Any:
    """Make an unbound copy of an EL function-like object (Function,
    AsyncFunction, GeneratorFunction, AsyncGeneratorFunction) preserving
    its concrete calling convention and metadata."""
    bound = object.__new__(type(fn))
    for attr_name in ("name", "params", "body", "closure"):
        setattr(bound, attr_name, getattr(fn, attr_name))
    for attr_name in _FUNCTION_COPY_ATTRS:
        if hasattr(fn, attr_name):
            setattr(bound, attr_name, getattr(fn, attr_name))
    return bound


def bind_function(fn: Function, self_obj: ELInstance, owner_class: Optional["ELClass"] = None) -> Function:
    # Create a bound copy of Function that injects 'self' when called
    bound = _clone_callable_fn(fn)
    setattr(bound, '_bound_self', self_obj)
    if owner_class is not None:
        setattr(bound, '_bound_class', owner_class)
    return bound


def bind_async_function(fn: AsyncFunction, self_obj: ELInstance, owner_class: Optional["ELClass"] = None) -> AsyncFunction:
    # Create a bound copy of AsyncFunction that injects 'self' when called
    bound = _clone_callable_fn(fn)
    setattr(bound, '_bound_self', self_obj)
    if owner_class is not None:
        setattr(bound, '_bound_class', owner_class)
    return bound


@dataclass
class ELSuper:
    current_class: "ELClass"
    instance: "ELInstance | ELClass"
    # True when this super() was created inside a classmethod: `instance`
    # then holds the bound cls (an ELClass), not an ELInstance, and
    # Functions found via the MRO walk are rebound the same way (as
    # classmethods), not as regular instance methods.
    is_classmethod: bool = False

    def get_attr(self, name: str):
        # Cooperative multiple inheritance: search must follow the C3 MRO
        # of the instance's *actual runtime class* (which may be a more
        # derived subclass than current_class, e.g. a mixin further up a
        # diamond hierarchy), starting right after current_class in that
        # MRO - not just current_class's own single-parent `.base` chain,
        # which breaks any class accessed through multiple inheritance.
        from .builtins import PropertyDescriptor, ClassMethodDescriptor, StaticMethodDescriptor
        runtime_cls = self.instance if self.is_classmethod else self.instance.cls
        mro = _c3_mro(runtime_cls)
        start = 0
        for i, c in enumerate(mro):
            if c is self.current_class:
                start = i + 1
                break
        for base in mro[start:]:
            if name in base.attrs:
                val = base.attrs[name]
                if isinstance(val, StaticMethodDescriptor):
                    return val.func
                if isinstance(val, ClassMethodDescriptor):
                    val = val.func
                    if val is None:
                        raise RuntimeErrorEL(f"classmethod '{name}' has no function")
                    if isinstance(val, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)):
                        bound = _clone_callable_fn(val)
                    else:
                        return val
                    # Bind to the *original* cls (self.instance), not base,
                    # matching Python's super() classmethod semantics.
                    setattr(bound, '_bound_class_only', self.instance)
                    setattr(bound, '_bound_class', base)
                    return bound
                if isinstance(val, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)):
                    if self.is_classmethod:
                        bound = _clone_callable_fn(val)
                        setattr(bound, '_bound_class_only', self.instance)
                        setattr(bound, '_bound_class', base)
                        return bound
                    if isinstance(val, AsyncFunction):
                        return bind_async_function(val, self.instance, base)
                    bound = _clone_callable_fn(val)
                    setattr(bound, '_bound_self', self.instance)
                    setattr(bound, '_bound_class', base)
                    return bound
                if isinstance(val, PropertyDescriptor):
                    return _PropertyAccessor(val, self.instance, base)
                return val
        if name == '__init__':
            # The implicit `object` base at the end of every MRO provides
            # a no-op __init__ that accepts (and ignores) any arguments -
            # cooperative multiple inheritance chains routinely call
            # super().__init__(**kwargs) all the way to the end of the
            # MRO (e.g. class A(object): def __init__(self, **kwargs):
            # super().__init__(**kwargs)), and real Python's object
            # silently absorbs that final call rather than erroring.
            return BuiltinFunction('__init__', lambda interp, args, kwargs=None: None)
        if name == '__new__':
            # Likewise, object.__new__(cls) is the implicit fallback a
            # custom __new__ delegates to via super().__new__(cls) (e.g.
            # a singleton pattern) when no other class in the MRO
            # defines its own __new__ - it just allocates a bare
            # instance of whatever class was passed in.
            return BuiltinFunction('__new__', lambda interp, args, kwargs=None: ELInstance(args[0]))
        if name == '__init_subclass__':
            # object.__init_subclass__(cls, **kwargs) is likewise a no-op
            # that accepts (and ignores) any keyword arguments - a
            # cooperative __init_subclass__ override routinely ends with
            # `super().__init_subclass__(**kwargs)`, which real Python's
            # object absorbs silently as the end of the chain.
            return BuiltinFunction('__init_subclass__', lambda interp, args, kwargs=None: None)
        if not self.is_classmethod and name in ('__repr__', '__str__', '__eq__', '__ne__', '__hash__'):
            # object's other implicit default dunders, reachable the same
            # way (super().__repr__() etc. inside a method that overrides
            # one of these but still wants the base behavior) - identity-
            # based equality/hash and the generic "<ClassName object at
            # 0x...>" repr, matching real Python's object defaults.
            inst = self.instance
            if name == '__repr__' or name == '__str__':
                return BuiltinFunction(name, lambda interp, args, kwargs=None: f"<{inst.cls.name} object at {hex(id(inst))}>")
            if name == '__eq__':
                return BuiltinFunction(name, lambda interp, args, kwargs=None: inst is args[0])
            if name == '__ne__':
                return BuiltinFunction(name, lambda interp, args, kwargs=None: inst is not args[0])
            if name == '__hash__':
                return BuiltinFunction(name, lambda interp, args, kwargs=None: id(inst))
        raise _attribute_error(f"Attribute '{name}' not found in super of '{self.current_class.name}'")


@dataclass
class BuiltinFunction:
    name: str
    impl: Callable[["Interpreter", List[Any], Dict[str, Any]], Any]

    def __repr__(self):
        # A builtin type wrapper (int/float/bool/str/...), tagged with
        # _python_type so isinstance()/issubclass() see the real type,
        # should also *print* like that type, not like a function -
        # matching Python's `str(int)` == "<class 'int'>".
        python_type = getattr(self, '_python_type', None)
        if python_type is not None:
            return f"<class '{python_type.__name__}'>"
        return f"<built-in function {self.name}>"

    def __call__(self, interp: "Interpreter", args: List[Any]):
        # Keyword args are captured on the callee similarly to Function
        kw = getattr(self, '_pending_kw_capture', {}) if hasattr(self, '_pending_kw_capture') else {}
        if hasattr(self, '_pending_kw_capture'):
            delattr(self, '_pending_kw_capture')
        return self.impl(interp, args, kw)


class ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class _ModuleDict(dict):
    """Namespace mapping for an imported module.

    Same dict representation as a plain EL dict (so module namespaces keep
    key-first dot access and `isinstance(m, dict)` stays true), but marks the
    object so introspection (`vars(m)`, `dir(m)`, `m.__dict__`) can treat it
    as a module namespace instead of an ordinary dict.
    """


class _ScopeDict(dict):
    """Live variable mapping backing an Env (globals()/locals()/__globals__).

    EL merges its helper builtins (get/keys/values/items/...) into the same
    top-level mapping globals() returns. Unlike plain EL dicts (where a key
    named like a method deliberately wins for module-namespace emulation),
    scope mappings must expose Python's real dict methods by attribute so
    `globals().get("x")` calls dict.get rather than the merged builtin `get`.

    When `_writes` is set (module loading), every assignment through the
    mapping records the name, so load_module can tell which names the module
    body actually defined/shadowed versus builtins merged in at setup.
    """

    _writes: Optional[set] = None

    def __setitem__(self, key, value):
        writes = self._writes
        if writes is not None:
            writes.add(key)
        super().__setitem__(key, value)


class Env:
    """Environment for variable storage with lexical scoping.

    Represents a scope in the interpreter's environment chain. Scopes can be nested,
    with child scopes having access to variables in parent scopes. Supports two
    types of scopes:

    - **Function/class/module scopes**: Normal lexical scopes where variables live
    - **Block scopes**: Temporary scopes for control flow (for/while) that walrus
      operator assignments skip to reach the enclosing function scope

    Attributes:
        parent: Parent environment in the scope chain, or None for global scope
        values: Dictionary mapping variable names to their values in this scope
        is_block_scope: True for for/while blocks, False for function/class/module scopes
    """

    def __init__(self, parent: Optional["Env"] = None, is_block_scope: bool = False,
                 is_class_scope: bool = False, is_comp_scope: bool = False):
        """Initialize a new environment.

        Args:
            parent: Parent environment to chain to, None for global scope
            is_block_scope: True if this is a block scope (for/while), False otherwise
            is_class_scope: True for a class body namespace. Like CPython, a
                class body namespace is visible to statements evaluated
                directly in the class body (including default/decorator/base
                expressions and the outermost iterable of a comprehension)
                but is skipped by name lookup from methods, lambdas, nested
                class bodies, and comprehension bodies defined inside it.
            is_comp_scope: True for a comprehension's (block-scoped) namespace,
                which hides any enclosing class body namespace from its body
                and conditions while still being transparent to ordinary
                enclosing function/module scopes.
        """
        self.parent = parent
        self.values: Dict[str, Any] = _ScopeDict()
        self.is_block_scope = is_block_scope
        self.is_class_scope = is_class_scope
        self.is_comp_scope = is_comp_scope
        self._global_names: set = set()
        self._nonlocal_names: set = set()
        # Names statically determined to be local to this scope (function
        # call envs only, see _setup_function_env) - reading one before it
        # is bound must raise UnboundLocalError rather than falling through
        # to an enclosing scope's variable of the same name.
        self._local_names: set = set()

    def define(self, name: str, value: Any):
        """Define a new variable in the current scope.

        Always creates the variable in this scope, even if a variable with the
        same name exists in a parent scope.

        Args:
            name: Variable name
            value: Value to assign
        """
        self.values[name] = value

    def assign(self, name: str, value: Any):
        """Assign a value to a variable.

        Matches Python's real scoping rule: a plain assignment (no `global`/
        `nonlocal`) always lands in the nearest enclosing *real* scope --
        the current function, class, or module body -- never reaching into
        an outer function, class, or the builtins/module-global scope just
        because a same-named variable happens to exist there.

        `if`/`while`/`for` bodies are *not* real scopes in Python (and
        aren't here either): assigning inside one still has to be able to
        update a variable that lives in the enclosing function, and a loop
        body that creates a brand new variable must have it land in that
        enclosing scope too (so it's visible after the loop, and across
        iterations). Those bodies run in an Env with is_block_scope=True
        for exactly this reason, so this walks up through any chain of
        block-scope envs (self included) to find either an existing
        binding, or the first non-block-scope env to create a new one in --
        and stops there. It never climbs past that real-scope boundary.

        Before this fix, assignment searched the *entire* chain regardless
        of scope kind, so e.g. a local `sum = 0` inside one function would
        find the builtin `sum` in the global/builtins scope and silently
        overwrite it there instead of creating a real local -- corrupting
        global state for the rest of the program.

        Args:
            name: Variable name
            value: Value to assign
        """
        # global/nonlocal overrides — delegate immediately to the right scope.
        # A `global`/`nonlocal` declared at the top of a function body is
        # marked on that function-call Env, but a nested `for` loop's own
        # body runs in a *separate* block-scope Env (created fresh per
        # loop, to hold the loop variable) whose own _global_names/
        # _nonlocal_names starts out empty - so an assignment reached only
        # through that nested Env (e.g. `global x` then `for ...: x += 1`)
        # needs to walk up through any chain of block-scope envs (mirroring
        # the plain-assignment walk below) to find where the declaration
        # actually landed, the same way a `while`/`if` body (which reuses
        # the declaring Env directly, with no new child Env) already does
        # implicitly.
        decl_env: Env = self
        while True:
            if name in decl_env._global_names:
                # Write to the root (global) scope
                e: Optional[Env] = decl_env
                while e.parent is not None:
                    e = e.parent
                e.values[name] = value
                return
            if name in decl_env._nonlocal_names:
                # Write to the nearest enclosing scope that defines name
                # (class body namespaces are not closure scopes).
                p = decl_env.parent
                while p is not None:
                    if not p.is_class_scope and name in p.values:
                        p.values[name] = value
                        return
                    p = p.parent
                raise RuntimeErrorEL(f"nonlocal: name '{name}' not found in enclosing scope")
            if decl_env.is_block_scope and decl_env.parent is not None:
                decl_env = decl_env.parent
                continue
            break
        env: Env = self
        while True:
            if name in env.values:
                env.values[name] = value
                return
            if env.is_block_scope and env.parent is not None:
                env = env.parent
                continue
            break
        # Not found anywhere within this real scope's chain of block
        # scopes -- create it in the owning real scope, not beyond.
        env.values[name] = value

    def assign_walrus(self, name: str, value: Any):
        """Assign for walrus operator (:=) - skips block scopes.

        The walrus operator creates variables in the enclosing function/class/module
        scope, not in block scopes like for/while/if. This method recursively skips
        any block scopes to reach the nearest function/class/module scope, then
        performs a normal assignment there.

        Example:
            if (x := 5) > 0:  # x is created in function scope, not if-block scope
                pass
            print(x)  # x is still accessible here

        Args:
            name: Variable name
            value: Value to assign
        """
        # If this is a block scope (for/while/if), delegate to parent
        if self.is_block_scope and self.parent:
            self.parent.assign_walrus(name, value)
            return
        # This is a function/class/module scope - use regular assign logic
        self.assign(name, value)

    def delete(self, name: str):
        """Delete a name binding for a `del name` statement.

        Mirrors assign()'s scope resolution: `del` inside a for-loop body
        runs in that loop's transient block-scope Env, but the name being
        deleted lives in the enclosing *real* scope, so walk through any
        chain of block scopes (self included) to that real scope before
        deleting. Also honors `global`/`nonlocal` declarations, which may
        live on an enclosing Env above a loop body's block scope.

        Raises RuntimeErrorEL tagged as NameError when no binding exists
        in the accessible scope.
        """
        decl_env: Env = self
        while True:
            if name in decl_env._global_names:
                e: Optional[Env] = decl_env
                while e.parent is not None:
                    e = e.parent
                if name in e.values:
                    del e.values[name]
                    return
                raise _name_error(f"name '{name}' is not defined")
            if name in decl_env._nonlocal_names:
                p = decl_env.parent
                while p is not None:
                    if not p.is_class_scope and name in p.values:
                        del p.values[name]
                        return
                    p = p.parent
                raise _name_error(f"name '{name}' is not defined")
            if decl_env.is_block_scope and decl_env.parent is not None:
                decl_env = decl_env.parent
                continue
            break
        env: Env = self
        while env.is_block_scope and env.parent is not None:
            env = env.parent
        if name in env.values:
            del env.values[name]
            return
        if name in env._local_names:
            raise _unbound_local_error(
                f"cannot access local variable '{name}' where it is not associated with a value"
            )
        raise _name_error(f"name '{name}' is not defined")

    def _visible_class_scope(self) -> Optional["Env"]:
        """Return the class-body Env whose namespace is visible from here.

        Class body namespaces are visible only to code evaluated directly
        in the class body: the class Env itself and any plain block-scope
        children (for/while bodies) it created. A comprehension scope or
        function call env starts below a class scope and must skip it, so
        this returns None for those. Returns the nearest class Env when the
        lookup originates directly in its body, else None.
        """
        env: Optional[Env] = self
        while env is not None and env.is_block_scope and not env.is_comp_scope:
            env = env.parent
        if env is not None and env.is_class_scope:
            return env
        return None

    def get(self, name: str) -> Any:
        """Retrieve a variable's value, searching up the scope chain.

        Looks for the variable in the current scope first, then recursively
        searches parent scopes until found or the global scope is reached.

        Class body namespaces are skipped unless this lookup originates
        directly in that class body (mirroring CPython: methods, lambdas,
        nested classes, and comprehensions defined in a class body cannot
        see the class's variables as bare names).

        Args:
            name: Variable name to look up

        Returns:
            The variable's value

        Raises:
            RuntimeErrorEL: If the variable is not defined in any scope
        """
        env: Optional[Env] = self
        visible_class = self._visible_class_scope()
        crossed_function = False
        while env is not None:
            if env.is_class_scope and env is not visible_class:
                # Skip an enclosing class body namespace (not a closure scope).
                crossed_function = True
                env = env.parent
                continue
            if name in env._global_names:
                e: Optional[Env] = env
                while e.parent is not None:
                    e = e.parent
                if name in e.values:
                    return e.values[name]
                raise _name_error(f"Undefined variable '{name}'")
            if name in env._nonlocal_names:
                p = env.parent
                while p is not None:
                    if not p.is_class_scope and name in p.values:
                        return p.values[name]
                    p = p.parent
                raise _name_error(f"Undefined variable '{name}'")
            if name in env.values:
                return env.values[name]
            if name in env._local_names:
                # A name that is local to the function currently executing
                # is an UnboundLocalError; the same name found in an
                # *enclosing* function's locals is a free variable referenced
                # before assignment, which CPython reports as NameError.
                if crossed_function:
                    raise _name_error(
                        f"cannot access free variable '{name}' where it is not associated with a value in enclosing scope"
                    )
                raise _unbound_local_error(
                    f"cannot access local variable '{name}' where it is not associated with a value"
                )
            if not env.is_block_scope:
                crossed_function = True
            env = env.parent
        raise _name_error(f"Undefined variable '{name}'")


class Interpreter:
    """The EL language interpreter.

    Executes EL programs by walking the Abstract Syntax Tree (AST) and
    evaluating expressions and statements. Maintains the execution environment,
    call stack, module cache, and debugger state.

    Key responsibilities:
    - Environment management (variable scopes)
    - Expression evaluation (eval_expr)
    - Statement execution (exec_stmt)
    - Function calls and async execution
    - Module importing and caching
    - Exception handling
    - Debugger integration

    Attributes:
        globals: Global environment (root scope)
        env: Current environment (changes as scopes are entered/exited)
        call_stack: Stack of (function_name, line, file) for error reporting
        module_cache: Cache of imported modules to avoid re-parsing
        module_search_path: Directories to search for imports
        current_file_name: Name of the currently executing file
        enable_ast_cache: Whether to use on-disk AST cache for imports
    """

    def __init__(self):
        """Initialize a new interpreter instance.

        Sets up the global environment, installs built-in functions, and
        initializes all interpreter state including debugger and caching.
        """
        self.globals = Env()
        self.env = self.globals
        # Exposed so plain-Python-callable builtins (e.g. list(), which
        # must stay a bare zero/one-arg callable so it works as a factory
        # passed into real Python code like collections.defaultdict(list))
        # can still reach an interpreter instance when they need to invoke
        # an EL method (e.g. a custom __iter__) on an ELInstance argument.
        self.globals._interp_ref = self  # type: ignore[attr-defined]
        self.install_builtins()
        # Like Python, a script run directly has __name__ == "__main__"
        # (load_module overrides this to the module's own name when
        # executing an imported .el module).
        self.globals.define('__name__', '__main__')
        # Always True in real Python outside the (now-removed) -O
        # optimized mode - EL has no such mode, so this is simply
        # always True, matching the common `if __debug__:` idiom.
        self.globals.define('__debug__', True)
        self.call_stack: list[tuple[str, int, str]] = []  # (function name, line, file)
        self._class_body_annotated_names_stack: list[list[str]] = []  # tracks `name: Type` order inside a class body, for e.g. @dataclass field discovery
        self.module_cache: dict[str, dict] = {}

        # Add stdlib directory to module search path
        import os
        stdlib_path = os.path.join(os.path.dirname(__file__), 'stdlib')
        # Optional: pure stdlib overlays for Phase 2 (pure EL implementations)
        pure_stdlib_path = os.path.join(os.path.dirname(__file__), 'pure_stdlib')

        # Default search path keeps original behavior
        default_paths: list[str] = ['.', stdlib_path]

        # If EL_PURE_STDLIB=1, prefer pure_stdlib overlay before stdlib
        import os as _os
        if _os.getenv('EL_PURE_STDLIB', '0') in ('1', 'true', 'True', 'yes', 'on') and \
                _os.path.isdir(pure_stdlib_path):
            self.module_search_path = ['.', pure_stdlib_path, stdlib_path]
        else:
            # Even without the opt-in, fall back to pure_stdlib (lowest
            # priority, after '.' and stdlib) for modules that only exist
            # there (enum, dataclasses, csv, contextlib, fractions,
            # statistics, uuid, html, ...) - otherwise importing any of
            # them fails outright by default, which is surprising for
            # such commonly-needed modules.
            self.module_search_path = default_paths + (
                [pure_stdlib_path] if _os.path.isdir(pure_stdlib_path) else []
            )

        self.current_exception = None
        self._current_raw_exception = None
        self._install_exception_classes()
        self.current_file_name: str = "<script>"
        self.last_stmt_line: int = 0
        self._source_line_cache: dict[str, list[str]] = {}
        # Track whether we're in an async execution context
        self._in_async_context: bool = False
        # Controls whether the on-disk AST cache is used for imports. Defaults to True.
        # Can be overridden by environment variable EL_DISABLE_AST_CACHE (truthy -> disable).
        self.enable_ast_cache: bool = True
        # Debugger state (opt-in)
        self._dbg_enabled: bool = False
        self._dbg_mode: str = 'cont'   # 'cont' | 'step' | 'next'
        self._dbg_next_depth: int | None = None
        # Breakpoints: (file, line) -> optional condition string
        self._dbg_breaks: dict[tuple[str, int], Optional[str]] = {}
        # Keep an ordered list for user-visible indices
        self._dbg_bp_list: list[tuple[str, int, Optional[str]]] = []
        self._dbg_cmd_queue: list[str] = []
        self._dbg_paused_once: bool = False
        # Watches: list of expressions evaluated on each pause
        self._dbg_watches: list[str] = []
        # Async generator yield collection (set during generator execution)
        self._generator_yields: Optional[List[Any]] = None

    def _install_exception_classes(self):
        base = ExceptionClass('BaseException')
        # `Exception` is the common base for ordinary exceptions (Python's
        # hierarchy: most errors derive from Exception, not directly from
        # BaseException - GeneratorExit is one of the few that doesn't,
        # so it keeps BaseException as its direct base). Without this,
        # `except Exception:` only worked by accident via the legacy
        # unknown-name catch-all.
        exc = ExceptionClass('Exception', base)
        value_err = ExceptionClass('ValueError', exc)
        runtime_err = ExceptionClass('RuntimeError', exc)
        stop_iter = ExceptionClass('StopIteration', exc)
        stop_async_iter = ExceptionClass('StopAsyncIteration', exc)
        generator_exit = ExceptionClass('GeneratorExit', base)
        self.globals.define('BaseException', base)
        self.globals.define('Exception', exc)
        self.globals.define('ValueError', value_err)
        self.globals.define('RuntimeError', runtime_err)
        self.globals.define('StopIteration', stop_iter)
        self.globals.define('StopAsyncIteration', stop_async_iter)
        self.globals.define('GeneratorExit', generator_exit)
        # Register common Python exception types so EL code can catch them
        self.globals.define('TypeError', TypeError)
        self.globals.define('AttributeError', AttributeError)
        self.globals.define('LookupError', LookupError)
        self.globals.define('KeyError', KeyError)
        self.globals.define('IndexError', IndexError)
        self.globals.define('ZeroDivisionError', ZeroDivisionError)
        self.globals.define('OverflowError', OverflowError)
        self.globals.define('OSError', OSError)
        self.globals.define('IOError', IOError)
        self.globals.define('FileNotFoundError', FileNotFoundError)
        self.globals.define('PermissionError', PermissionError)
        self.globals.define('NotImplementedError', NotImplementedError)
        self.globals.define('AssertionError', AssertionError)
        self.globals.define('NameError', NameError)
        self.globals.define('RecursionError', RecursionError)
        self.globals.define('ArithmeticError', ArithmeticError)
        self.globals.define('FloatingPointError', FloatingPointError)
        self.globals.define('UnicodeError', UnicodeError)
        self.globals.define('UnicodeDecodeError', UnicodeDecodeError)
        self.globals.define('UnicodeEncodeError', UnicodeEncodeError)
        self.globals.define('UnicodeTranslateError', UnicodeTranslateError)
        self.globals.define('ConnectionError', ConnectionError)
        self.globals.define('ConnectionResetError', ConnectionResetError)
        self.globals.define('ConnectionAbortedError', ConnectionAbortedError)
        self.globals.define('ConnectionRefusedError', ConnectionRefusedError)
        self.globals.define('BrokenPipeError', BrokenPipeError)
        self.globals.define('TimeoutError', TimeoutError)
        self.globals.define('BufferError', BufferError)
        self.globals.define('EOFError', EOFError)
        self.globals.define('ImportError', ImportError)
        self.globals.define('ModuleNotFoundError', ModuleNotFoundError)
        self.globals.define('SyntaxError', SyntaxError)
        self.globals.define('IndentationError', IndentationError)
        self.globals.define('TabError', TabError)
        self.globals.define('SystemError', SystemError)
        self.globals.define('SystemExit', SystemExit)
        self.globals.define('ReferenceError', ReferenceError)
        self.globals.define('KeyboardInterrupt', KeyboardInterrupt)
        self.globals.define('IsADirectoryError', IsADirectoryError)
        self.globals.define('NotADirectoryError', NotADirectoryError)
        self.globals.define('FileExistsError', FileExistsError)
        self.globals.define('InterruptedError', InterruptedError)
        self.globals.define('ProcessLookupError', ProcessLookupError)
        self.globals.define('ChildProcessError', ChildProcessError)
        self.globals.define('BlockingIOError', BlockingIOError)
        self.globals.define('UnboundLocalError', UnboundLocalError)
        self.globals.define('Warning', Warning)
        self.globals.define('DeprecationWarning', DeprecationWarning)
        self.globals.define('UserWarning', UserWarning)
        self.globals.define('RuntimeWarning', RuntimeWarning)
        self.globals.define('SyntaxWarning', SyntaxWarning)
        self.globals.define('FutureWarning', FutureWarning)
        self.globals.define('PendingDeprecationWarning', PendingDeprecationWarning)
        self.globals.define('ResourceWarning', ResourceWarning)
        # ExceptionGroup factory
        def _eg_factory(interp, args, kw):
            if len(args) < 2:
                raise RuntimeErrorEL("ExceptionGroup(message, exceptions) requires 2 arguments")
            return ELExceptionGroup(str(args[0]), list(args[1]))
        self.globals.define('ExceptionGroup', BuiltinFunction('ExceptionGroup', _eg_factory))

    def install_builtins(self):
        from .builtins import install_builtins as _install
        _install(self.globals)
        # Add language-aware builtins implemented here to avoid import cycles
        def _super_impl(interp: "Interpreter", args: List[Any], kwargs: Dict[str, Any]):
            if kwargs:
                raise RuntimeErrorEL("super() takes no keyword arguments")
            if len(args) == 2:
                # Explicit two-arg form super(type, obj_or_type): obj_or_type
                # is either an instance of type (bound form) or itself a
                # subclass of type (unbound/classmethod form) - the MRO
                # search resumes just past `type` either way.
                owner_cls, second = args[0], args[1]
                if not isinstance(owner_cls, ELClass):
                    raise RuntimeErrorEL("super() argument 1 must be a class")
                if isinstance(second, ELInstance):
                    if not any(c is owner_cls for c in _c3_mro(second.cls)):
                        raise _type_error(
                            f"super(type, obj): obj (instance of {second.cls.name}) "
                            f"is not an instance or subtype of type ({owner_cls.name})."
                        )
                    return ELSuper(owner_cls, second, False)
                if isinstance(second, ELClass):
                    if not any(c is owner_cls for c in _c3_mro(second)):
                        raise _type_error(
                            f"super(type, obj): obj ({second.name}) "
                            f"is not an instance or subtype of type ({owner_cls.name})."
                        )
                    return ELSuper(owner_cls, second, True)
                raise _type_error("super() argument 2 must be an instance or subtype of argument 1")
            if len(args) == 1:
                raise RuntimeErrorEL("super() with a single argument is not supported in EL")
            if args:
                raise RuntimeErrorEL("super() takes 0 or 2 arguments")
            # Expect to be called within a method: env should contain either
            # 'self' (instance methods) or 'cls' (classmethods), plus
            # '__bound_class__' identifying which class defines this method.
            is_classmethod = False
            try:
                inst = interp.env.get('self')
            except RuntimeErrorEL:
                try:
                    inst = interp.env.get('cls')
                except RuntimeErrorEL:
                    raise RuntimeErrorEL("super() called outside of a method")
                is_classmethod = True
            if not is_classmethod and not isinstance(inst, ELInstance):
                raise RuntimeErrorEL("super() requires 'self' to be an instance")
            if is_classmethod and not isinstance(inst, ELClass):
                raise RuntimeErrorEL("super() requires 'cls' to be a class")
            try:
                owner_cls = interp.env.get('__bound_class__')
            except RuntimeErrorEL:
                raise RuntimeErrorEL("super() cannot determine the current class")
            if not isinstance(owner_cls, ELClass):
                raise RuntimeErrorEL("super() internal error: invalid class context")
            return ELSuper(owner_cls, inst, is_classmethod)
        self.globals.define('super', BuiltinFunction('super', _super_impl))

        # Install FFI builtins (Python.* namespace)
        self._install_ffi_builtins()

    def _install_ffi_builtins(self):
        """Install Python FFI builtins"""
        from .ffi import ffi_import, ffi_type, ffi_isinstance, ffi_dir

        # Install as top-level functions (not nested in Python namespace to avoid keyword issues)
        self.globals.define('py_import', BuiltinFunction('py_import', ffi_import))
        self.globals.define('py_type', BuiltinFunction('py_type', ffi_type))
        self.globals.define('py_isinstance', BuiltinFunction('py_isinstance', ffi_isinstance))
        self.globals.define('py_dir', BuiltinFunction('py_dir', ffi_dir))

    # --- Debugger internals ---
    def debug_enable(self, pause_at_start: bool = True):
        self._dbg_enabled = True
        # By default, break at first statement when debugger is enabled.
        # Callers may disable this to rely solely on explicit breakpoints.
        self._dbg_mode = 'step' if pause_at_start else 'cont'
        self._dbg_paused_once = False
        if not hasattr(self, '_dbg_json'):
            self._dbg_json = False  # when True, emit JSON pause events to stderr
        if not hasattr(self, '_dbg_event_seq'):
            self._dbg_event_seq = 0

    def debug_set_breakpoints(self, bps: list[tuple[str, int, Optional[str]]]):
        # Accept triplets (file, line, cond) or degrade cond=None if missing
        self._dbg_breaks = {}
        self._dbg_bp_list = []
        seen: set[tuple[str, int]] = set()
        for bp in bps:
            try:
                f, ln, cond = bp  # type: ignore[misc]
            except Exception:
                f, ln = bp[0], bp[1]  # type: ignore[index]
                cond = None
            key = (f, ln)
            if key in seen:
                continue
            seen.add(key)
            self._dbg_breaks[key] = cond
            self._dbg_bp_list.append((f, ln, cond))

    def debug_feed_commands(self, commands: str):
        import re as _re
        # Split on ; or , only to preserve spaces inside expressions for p/watch commands
        parts = [x.strip() for x in _re.split(r'[;,]+', commands) if x and x.strip()]
        self._dbg_cmd_queue.extend(parts)

    def debug_add_watch(self, expr: str):
        if isinstance(expr, str) and expr.strip():
            self._dbg_watches.append(expr.strip())

    def _maybe_debug_pause(self):
        if not getattr(self, '_dbg_enabled', False):
            return
        file = str(Path(self.current_file_name).resolve()) if isinstance(self.current_file_name, str) and self.current_file_name else '<script>'
        line = int(self.last_stmt_line or 0)
        # Decide if we should pause
        should_break = False
        depth = len(self.call_stack)
        br_cond = None
        # Capture start site markers for step/next semantics
        start_file = getattr(self, '_dbg_start_file', None)
        start_line = getattr(self, '_dbg_start_line', None)
        if isinstance(getattr(self, '_dbg_breaks', None), dict) and (file, line) in self._dbg_breaks:
            br_cond = self._dbg_breaks.get((file, line))
            should_break = True
        elif getattr(self, '_dbg_mode', 'cont') == 'step':
            # For single-step, pause only after we move beyond the starting site
            if not (start_file == file and isinstance(start_line, int) and start_line == line):
                should_break = True
        elif getattr(self, '_dbg_mode', 'cont') == 'next' and getattr(self, '_dbg_next_depth', None) is not None:
            nd = getattr(self, '_dbg_next_depth')
            # Do not pause while deeper than the starting depth (inside a callee)
            if depth < nd:
                should_break = True
            elif depth == nd:
                # At same depth: wait until we move off the starting site
                if not (start_file == file and isinstance(start_line, int) and start_line == line):
                    should_break = True
        if not should_break:
            return
        # Evaluate conditional breakpoint if present; if falsey, skip pause
        if br_cond is not None and isinstance(br_cond, str) and br_cond.strip():
            try:
                if not self.truthy(self._eval_in_env(br_cond, self.env)):
                    return
            except Exception:
                # If condition fails to eval, ignore condition and pause
                pass
        self._debug_loop(file, line)

    def _debug_loop(self, file: str, line: int):
        import sys as _sys
        import os as _os
        # Determine function name and condition/reason
        fn_name = self.call_stack[-1][0] if self.call_stack else '<module>'
        has_bp = isinstance(getattr(self, '_dbg_breaks', None), dict) and ((file, line) in self._dbg_breaks)
        br_cond = self._dbg_breaks.get((file, line)) if has_bp else None
        reason = 'breakpoint' if has_bp else ('step' if self._dbg_mode == 'step' else ('next' if self._dbg_mode == 'next' else 'pause'))
        if getattr(self, '_dbg_json', False):
            # Optional path normalization for JSON consumers
            try:
                _paths_mode = getattr(self, '_dbg_json_paths', None)
            except Exception:
                _paths_mode = None
            def _norm_path(p: str) -> str:
                try:
                    pn = str(_os.path.abspath(p))
                except Exception:
                    pn = str(p)
                if _paths_mode == 'posix':
                    try:
                        return pn.replace('\\', '/')
                    except Exception:
                        return pn
                return pn
            # Build watches snapshot
            watches_list: list[dict[str, Any]] = []
            # Ensure values are JSON-serializable; fallback to repr for complex objects
            def _json_safe(v: Any) -> Any:
                try:
                    if v is None or isinstance(v, (bool, int, float, str)):
                        return v
                    if isinstance(v, (list, tuple)):
                        return [ _json_safe(x) for x in v ]
                    if isinstance(v, dict):
                        return { str(_json_safe(k)): _json_safe(val) for k, val in v.items() }
                except Exception:
                    pass
                try:
                    return repr(v)
                except Exception:
                    return '<unrepr>'
            for w in getattr(self, '_dbg_watches', []) or []:
                entry: dict[str, Any] = {'expr': w}
                try:
                    val = self._eval_in_env(w, self.env)
                    entry['value'] = _json_safe(val)
                except Exception as _e:
                    entry['error'] = str(_e)
                watches_list.append(entry)
            evt: dict[str, Any] = {
                'event': 'pause',
                'seq': int(getattr(self, '_dbg_event_seq', 0)),
                'file': _norm_path(file),
                'line': int(line),
                'function': fn_name,
                'reason': reason,
                'engine': 'interp',
                'schema_version': 1,
                'condition': br_cond,
                'watches': watches_list,
            }
            # Verbose mode: include frames and locals
            if getattr(self, '_dbg_json_verbose', False):
                try:
                    frames: list[dict[str, Any]] = []
                    for name, ln, f in self.call_stack:
                        frames.append({'function': name, 'line': int(ln), 'file': _norm_path(f)})
                    evt['frames'] = frames
                except Exception:
                    pass
                try:
                    # Snapshot locals in current scope (shallow copy, non-serializable values will be best-effort JSON encoded by Python)
                    if hasattr(self, 'env') and hasattr(self.env, 'values'):
                        # Sanitize locals for JSON consumers
                        evt['locals'] = { str(k): _json_safe(v) for k, v in dict(self.env.values).items() }
                except Exception:
                    pass
            # Optionally include a breakpoint listing when 'bl' is the next queued command
            try:
                next_cmd = None
                if self._dbg_cmd_queue:
                    try:
                        next_cmd = str(self._dbg_cmd_queue[0]).strip().lower()
                    except Exception:
                        next_cmd = None
                if next_cmd == 'bl':
                    try:
                        bp_json: list[dict[str, Any]] = []
                        for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, start=1):
                            bp_json.append({
                                'index': i,
                                'file': _norm_path(bf),
                                'line': bln,
                                'condition': bcond,
                            })
                        evt['breakpoints'] = bp_json
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                import json as _json
                _line = _json.dumps(evt, ensure_ascii=False)
                print(_line, file=_sys.stderr)
                # Optional tee to a file if configured by CLI
                try:
                    _out_path = getattr(self, '_dbg_json_out', None)
                except Exception:
                    _out_path = None
                if isinstance(_out_path, str) and _out_path:
                    try:
                        with open(_out_path, 'a', encoding='utf-8') as _fp:
                            _fp.write(_line + "\n")
                    except Exception:
                        pass
            except Exception:
                # Fallback to a compact text when JSON fails
                print(f"[DBG/JSONFAIL] {Path(file).name}:{line} in {fn_name}", file=_sys.stderr)
            # bump seq
            try:
                self._dbg_event_seq = int(getattr(self, '_dbg_event_seq', 0)) + 1
            except Exception:
                self._dbg_event_seq = 0
        else:
            # Print location and a short excerpt in human mode
            src_line = self._get_source_line(file, line)
            prompt = f"[DBG] {Path(file).name}:{line} in {fn_name}\n> {src_line}"
            print(prompt, file=_sys.stderr)
            # Optional inline 'bl' listing if requested as the next queued command
            try:
                next_cmd_txt = None
                if self._dbg_cmd_queue:
                    next_cmd_txt = str(self._dbg_cmd_queue[0]).strip().lower()
                if next_cmd_txt == 'bl':
                    if not self._dbg_bp_list:
                        print("<no breakpoints>", file=_sys.stderr)
                    else:
                        for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, 1):
                            cond_s = f"?{bcond}" if bcond else ""
                            print(f"  {i}: {Path(bf).name}:{bln}{cond_s}", file=_sys.stderr)
            except Exception:
                pass
        # Show watches
        if getattr(self, '_dbg_watches', None):
            for w in self._dbg_watches:
                try:
                    val = self._eval_in_env(w, self.env)
                    print(f"  watch {w} => {val}", file=_sys.stderr)
                except Exception as _e:
                    print(f"  watch {w} => <error: {_e}>", file=_sys.stderr)
        # Consume commands from queue or stdin
        while True:
            cmd = None
            if self._dbg_cmd_queue:
                cmd = self._dbg_cmd_queue.pop(0)
            else:
                try:
                    if getattr(self, '_dbg_json', False):
                        # In JSON mode, do not prompt on stdin; auto-continue when no scripted commands
                        cmd = 'c'
                    else:
                        print("(c=cont, n=next, s=step, bt=stack, l=list, p expr, w expr, b spec, bl, bd N, bc, wl, wd N, wc, help)", file=_sys.stderr)
                        cmd = input("dbg> ").strip()
                except Exception:
                    cmd = 'c'
            if isinstance(cmd, str) and cmd:
                # Normalize: retain original for payload after first token
                low = cmd.lower()
            else:
                low = 'c'
            if low in ('c', 'r', 'cont', 'continue'):
                self._dbg_mode = 'cont'
                self._dbg_next_depth = None
                # Clear start markers
                try:
                    self._dbg_start_file = None
                    self._dbg_start_line = None
                except Exception:
                    pass
                return
            if low in ('n', 'next'):
                self._dbg_mode = 'next'
                self._dbg_next_depth = len(self.call_stack)
                # Record starting site (file/line) to avoid immediate re-pause
                try:
                    self._dbg_start_file = file
                    self._dbg_start_line = int(line)
                except Exception:
                    pass
                return
            if low in ('s', 'step'):
                self._dbg_mode = 'step'
                # Record starting site (file/line) to avoid immediate re-pause
                try:
                    self._dbg_start_file = file
                    self._dbg_start_line = int(line)
                except Exception:
                    pass
                return
            if low in ('bt', 'where', 'stack'):
                self._print_stack(_sys)
                continue
            if low in ('l', 'list'):
                self._print_context(file, line, _sys)
                continue
            # Print current expression value
            if low.startswith('p '):
                expr = cmd[2:].strip()
                if expr:
                    try:
                        val = self._eval_in_env(expr, self.env)
                        print(val, file=_sys.stderr)
                    except Exception as _e:
                        print(f"<error: {_e}>", file=_sys.stderr)
                continue
            # Add a watch expression (persist across pauses)
            if low.startswith('w '):
                expr = cmd[2:].strip()
                if expr:
                    self.debug_add_watch(expr)
                    print(f"added watch: {expr}", file=_sys.stderr)
                continue
            # List watches
            if low == 'wl':
                if not self._dbg_watches:
                    print("<no watches>", file=_sys.stderr)
                else:
                    for i, w in enumerate(self._dbg_watches, 1):
                        print(f"  {i}: {w}", file=_sys.stderr)
                continue
            # Delete a watch by index
            if low.startswith('wd '):
                arg = cmd[3:].strip()
                try:
                    idx = int(arg)
                    if 1 <= idx <= len(self._dbg_watches):
                        removed = self._dbg_watches.pop(idx - 1)
                        print(f"removed watch: {removed}", file=_sys.stderr)
                    else:
                        print("invalid watch index", file=_sys.stderr)
                except Exception:
                    print("usage: wd N", file=_sys.stderr)
                continue
            # Clear all watches
            if low == 'wc':
                self._dbg_watches.clear()
                print("cleared watches", file=_sys.stderr)
                continue
            # Breakpoint commands: add/list/delete/clear
            if low.startswith('b '):
                spec = cmd[2:].strip()
                if spec:
                    bp = self._parse_break_spec(spec, file)
                    if bp is None:
                        print("invalid breakpoint spec", file=_sys.stderr)
                    else:
                        f, ln, cond = bp
                        key = (f, ln)
                        if key not in self._dbg_breaks:
                            self._dbg_breaks[key] = cond
                            self._dbg_bp_list.append(bp)
                        else:
                            self._dbg_breaks[key] = cond
                        cond_s = f"?{cond}" if cond else ""
                        print(f"added breakpoint: {Path(f).name}:{ln}{cond_s}", file=_sys.stderr)
                continue
            if low == 'bl':
                if not self._dbg_bp_list:
                    print("<no breakpoints>", file=_sys.stderr)
                else:
                    for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, 1):
                        cond_s = f"?{bcond}" if bcond else ""
                        print(f"  {i}: {Path(bf).name}:{bln}{cond_s}", file=_sys.stderr)
                continue
            if low.startswith('bd '):
                arg = cmd[3:].strip()
                try:
                    idx = int(arg)
                    if 1 <= idx <= len(self._dbg_bp_list):
                        bf, bln, _ = self._dbg_bp_list.pop(idx - 1)
                        self._dbg_breaks.pop((bf, bln), None)
                        print("removed breakpoint", file=_sys.stderr)
                    else:
                        print("invalid breakpoint index", file=_sys.stderr)
                except Exception:
                    print("usage: bd N", file=_sys.stderr)
                continue
            if low == 'bc':
                self._dbg_bp_list.clear()
                self._dbg_breaks.clear()
                print("cleared breakpoints", file=_sys.stderr)
                continue
            if low in ('h', 'help', '?'):
                # Keep the canonical help line stable for tests
                print("commands: c, n, s, bt, l, p <expr>, w <expr>, wl, wd N, wc, b <spec>, bl, bd N, bc", file=_sys.stderr)
                print("aliases: r = continue", file=_sys.stderr)
                continue
            # Unknown -> help then continue loop
            print("Unknown command. Use c, n, s, bt, l, p <expr>, w <expr>.", file=_sys.stderr)

    def _print_stack(self, _sys):
        if not self.call_stack:
            print("<no stack>", file=_sys.stderr)
            return
        for name, ln, f in reversed(self.call_stack):
            print(f"  at {Path(f).name}:{ln} in {name}", file=_sys.stderr)

    def _print_context(self, file: str, line: int, _sys):
        lines = self._get_source_lines(file)
        if not lines:
            return
        start = max(1, line - 2)
        end = min(len(lines), line + 2)
        for i in range(start, end + 1):
            prefix = '->' if i == line else '  '
            print(f"{prefix} {i:4d} | {lines[i-1].rstrip()}", file=_sys.stderr)

    def _get_source_lines(self, file: str) -> list[str]:
        key = str(Path(file).resolve())
        if key in self._source_line_cache:
            return self._source_line_cache[key]
        try:
            txt = Path(file).read_text(encoding='utf-8')
            lines = txt.splitlines()
            self._source_line_cache[key] = lines
            return lines
        except Exception:
            return []

    def _get_source_line(self, file: str, line: int) -> str:
        lines = self._get_source_lines(file)
        if 1 <= line <= len(lines):
            return lines[line - 1].rstrip()
        return ''

    def _eval_in_env(self, expr_src: str, env: Env) -> Any:
        # Very small expression evaluator: reuse parser/lexer on the fly for a single expression
        try:
            from .lexer import Lexer as _Lexer
            from .parser import Parser as _Parser
            from .ast_nodes import ExprStmt as _ExprStmt, Block as _Block
            toks = _Lexer(expr_src).lex()
            ast = _Parser(toks).parse()
            # Expect a single expression statement; if multiple, evaluate last expression value
            last_val = None
            prev = self.env
            try:
                self.env = env
                if isinstance(ast, _Block):
                    for st in ast.statements:
                        if isinstance(st, _ExprStmt):
                            last_val = self.eval_expr(st.expr)
                return last_val
            finally:
                self.env = prev
        except Exception as e:
            raise e

    def _parse_break_spec(self, spec: str, default_file: str) -> Optional[tuple[str, int, Optional[str]]]:
        s = spec.strip()
        if not s:
            return None
        cond = None
        if '?' in s:
            s, cond = s.split('?', 1)
            cond = cond.strip() or None
        if ':' in s:
            f, ln = s.rsplit(':', 1)
            f = f.strip()
            try:
                line = int(ln.strip())
            except Exception:
                return None
            if not f:
                f = default_file
            return (str(Path(f).resolve()), line, cond)
        # Only line
        try:
            line = int(s)
        except Exception:
            return None
        return (str(Path(default_file).resolve()), line, cond)

    def _extract_docstring(self, block: Block) -> Optional[str]:
        """A function/class body's leading bare string-literal statement
        is its docstring, matching Python - previously never extracted
        anywhere, so `.__doc__` on a def/class fell through to whatever
        unrelated attribute Python's own attribute-lookup protocol found
        (e.g. the dataclass-generated `__doc__` on Function's own class,
        a constructor-signature string having nothing to do with the
        actual docstring)."""
        if not block.statements:
            return None
        first = block.statements[0]
        if isinstance(first, ExprStmt) and isinstance(first.expr, Literal) and isinstance(first.expr.value, str):
            return first.expr.value
        return None

    def _contains_yield(self, block: Block) -> bool:
        """Check if a block contains any yield expressions"""
        from .ast_nodes import Yield, YieldFrom, ExprStmt, Assign, Return, If, While, For, TryExcept, With, FuncDef

        def check_expr(expr) -> bool:
            if isinstance(expr, (Yield, YieldFrom)):
                return True
            # Check all sub-expressions
            for attr_name in dir(expr):
                if attr_name.startswith('_'):
                    continue
                attr = getattr(expr, attr_name, None)
                if isinstance(attr, Expr):
                    if check_expr(attr):
                        return True
                elif isinstance(attr, list):
                    for item in attr:
                        if isinstance(item, Expr) and check_expr(item):
                            return True
            return False

        def check_stmt(stmt) -> bool:
            if isinstance(stmt, ExprStmt):
                return check_expr(stmt.expr)
            elif isinstance(stmt, Assign):
                return check_expr(stmt.value)
            elif isinstance(stmt, Return):
                if stmt.value:
                    return check_expr(stmt.value)
            elif isinstance(stmt, If):
                if check_expr(stmt.cond):
                    return True
                if check_block(stmt.then_branch):
                    return True
                for cond, blk in stmt.elifs:
                    if check_expr(cond) or check_block(blk):
                        return True
                if stmt.else_branch and check_block(stmt.else_branch):
                    return True
            elif isinstance(stmt, While):
                if check_expr(stmt.cond) or check_block(stmt.body):
                    return True
            elif isinstance(stmt, For):
                if check_expr(stmt.iterable) or check_block(stmt.body):
                    return True
            elif isinstance(stmt, TryExcept):
                if check_block(stmt.try_block):
                    return True
                for _, _, handler_block in stmt.handlers:
                    if check_block(handler_block):
                        return True
                if stmt.else_block and check_block(stmt.else_block):
                    return True
                if stmt.finally_block and check_block(stmt.finally_block):
                    return True
            elif isinstance(stmt, With):
                if check_expr(stmt.expr) or check_block(stmt.body):
                    return True
            elif isinstance(stmt, FuncDef):
                # Don't check nested functions
                pass
            return False

        def check_block(blk: Block) -> bool:
            for stmt in blk.statements:
                if check_stmt(stmt):
                    return True
            return False

        return check_block(block)

    # Execution
    def exec(self, block: Block):
        """Execute a program (top-level entry point).

        Main entry point for executing an EL program. Executes all statements
        in the block and catches/augments any runtime errors with traceback info.

        Args:
            block: The AST block (program) to execute

        Raises:
            RuntimeErrorEL: If any error occurs during execution, with augmented
                           traceback information
        """
        try:
            self.exec_block(block, self.env)
        except RuntimeErrorEL as e:
            raise self._augment_error(e)

    def exec_block(self, block: Block, env: Env):
        """Execute a block of statements in a specific environment.

        Temporarily switches to the given environment, executes all statements
        in the block sequentially, then restores the previous environment.
        This is used for function bodies, class bodies, and control flow blocks.

        Args:
            block: The AST block containing statements to execute
            env: The environment (scope) in which to execute the block
        """
        prev = self.env
        try:
            self.env = env
            for stmt in block.statements:
                self.last_stmt_line = getattr(stmt, 'line', 0)
                self.exec_stmt(stmt)
        finally:
            self.env = prev

    async def exec_block_async(self, block: Block, env: Env):
        """Async version of exec_block for executing async function bodies.

        Similar to exec_block, but:
        - Marks the interpreter as being in async context
        - Statements are executed with async support (await, async for, etc.)
        - Can be awaited by the caller

        Args:
            block: The AST block containing statements to execute
            env: The environment (scope) in which to execute the block
        """
        prev = self.env
        prev_async = self._in_async_context
        try:
            self.env = env
            self._in_async_context = True
            for stmt in block.statements:
                self.last_stmt_line = getattr(stmt, 'line', 0)
                # Use async version of exec_stmt
                await self.exec_stmt_async(stmt)
        finally:
            self.env = prev
            self._in_async_context = prev_async
            self._in_async_context = prev_async

    async def exec_stmt_async(self, stmt: Stmt):
        """Async version of exec_stmt - handles awaits properly"""
        # Save the current environment to protect against corruption from concurrent coroutines
        saved_env = self.env

        # Debugger: pause before executing each statement when enabled
        try:
            self._maybe_debug_pause()
        except AttributeError:
            pass

        try:
            if isinstance(stmt, ExprStmt):
                result = await self.eval_expr_async(stmt.expr)
                return
            if isinstance(stmt, Assign):
                # Handle attribute assignment via name with dots
                if '.' in stmt.name:
                    parts = stmt.name.split('.')
                    target = self.env.get(parts[0])
                    for p in parts[1:-1]:
                        if isinstance(target, dict):
                            target = target[p]
                        elif isinstance(target, ELInstance):
                            target = target.get_attr(p)
                        elif isinstance(target, ELClass):
                            target = target.get_attr(p)
                        else:
                            raise _set_attr_type_error(target, p)
                    final_attr = parts[-1]
                    value = await self.eval_expr_async(stmt.value)
                    # Restore environment after await
                    self.env = saved_env
                    if isinstance(target, dict):
                        target[final_attr] = value
                    elif isinstance(target, ELInstance):
                        target.set_attr(final_attr, value)
                    elif isinstance(target, ELClass):
                        target.set_attr(final_attr, value)
                    elif isinstance(target, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction, BuiltinFunction)):
                        setattr(target, final_attr, value)
                    else:
                        raise _set_attr_type_error(target, final_attr)
                else:
                    val = await self.eval_expr_async(stmt.value)
                    # Restore environment after await
                    self.env = saved_env
                    self.env.assign(stmt.name, val)
                return
            if isinstance(stmt, Return):
                value = await self.eval_expr_async(stmt.value) if stmt.value is not None else None
                # Restore environment after await
                self.env = saved_env
                raise ReturnSignal(value)
            if isinstance(stmt, TryExcept):
                # Preserve any enclosing except handler's active exception
                # across this statement - an inner try/except completing
                # must not clear the outer handler's exception and break a
                # following bare `raise`.
                prev_current_exception = self.current_exception
                prev_raw_exception = getattr(self, '_current_raw_exception', None)
                if stmt.except_star_handlers:
                    # except* (exception groups) in async context -
                    # previously not handled here at all, so `except*`
                    # clauses inside an async function were silently
                    # ignored and the exception group propagated. Mirrors
                    # the sync except* implementation.
                    pending_exc = None
                    try:
                        await self.exec_block_async(stmt.try_block, self.env)
                        self.env = saved_env
                    except UserExceptionEL as ue:
                        self.env = saved_env
                        exc_obj = ue.value
                        if isinstance(exc_obj, ELExceptionGroup):
                            group = exc_obj
                        else:
                            group = ELExceptionGroup('', [exc_obj])
                        unhandled = list(group.exceptions)
                        for type_name, var_name, block in stmt.except_star_handlers:
                            try:
                                cls = self.env.get(type_name) if type_name else None
                            except RuntimeErrorEL:
                                cls = None
                            def _match_ex(ex):
                                if cls is None:
                                    return True
                                if isinstance(cls, type) and issubclass(cls, BaseException):
                                    return isinstance(ex, cls)
                                if isinstance(cls, ExceptionClass):
                                    return (isinstance(ex, dict) and
                                            isinstance(ex.get('__type__'), ExceptionClass) and
                                            ex['__type__'].name == cls.name)
                                if isinstance(cls, ELClass):
                                    return _exc_matches_elclass(ex, cls)
                                return False
                            matched, remaining = _split_except_star_children(unhandled, _match_ex)
                            if matched:
                                sub_group = ELExceptionGroup(group.message, matched)
                                if var_name:
                                    self.env.assign(var_name, sub_group)
                                prev_handler_current = self.current_exception
                                prev_handler_raw = getattr(self, '_current_raw_exception', None)
                                self.current_exception = sub_group
                                self._current_raw_exception = None
                                try:
                                    await self.exec_block_async(block, self.env)
                                except BaseException as handler_exc:
                                    if not isinstance(handler_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                                        self._attach_implicit_context(handler_exc, self.current_exception)
                                        pending_exc = handler_exc
                                    raise
                                finally:
                                    self._unbind_except_target(self.env, var_name)
                                    self.current_exception = prev_handler_current
                                    self._current_raw_exception = prev_handler_raw
                                self.env = saved_env
                                unhandled = remaining
                        if unhandled:
                            remaining_group = ELExceptionGroup(group.message, unhandled)
                            pending_exc = UserExceptionEL(remaining_group)
                            raise pending_exc
                    except BaseException as py_exc:
                        # Same reasoning as the sync except* path: a raw
                        # Python BaseExceptionGroup (e.g. from a real
                        # asyncio.TaskGroup's __aexit__) bypasses
                        # UserExceptionEL entirely, so except* needs its
                        # own fallback to match against it here too. Must
                        # be BaseException, not Exception, so it also
                        # matches a raw KeyboardInterrupt/SystemExit.
                        self.env = saved_env
                        if isinstance(py_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                            raise
                        if isinstance(py_exc, BaseExceptionGroup):
                            raw_unhandled = list(py_exc.exceptions)
                            group_message = py_exc.message
                        else:
                            raw_unhandled = [py_exc]
                            group_message = ''
                        # Each raw sub-exception may itself be a
                        # UserExceptionEL wrapping an EL-level exception
                        # value (ELInstance, or a dict {'__type__':...}
                        # for a builtin like ValueError) rather than a
                        # real Python exception instance - unwrap to
                        # that value for matching/binding, the same
                        # value shape a plain `except ValueError as e:`
                        # would bind to `e`.
                        unhandled = [ue.value if isinstance(ue, UserExceptionEL) else ue for ue in raw_unhandled]
                        for type_name, var_name, block in stmt.except_star_handlers:
                            if not type_name:
                                cls = None
                                match_all = True
                            else:
                                match_all = False
                                try:
                                    cls = self.env.get(type_name)
                                except RuntimeErrorEL:
                                    cls = None
                            def _match_ex(ex):
                                if match_all:
                                    return True
                                ex_type = _exc_type_of(ex)
                                if isinstance(cls, type) and issubclass(cls, BaseException):
                                    if isinstance(ex, cls):
                                        return True
                                    if isinstance(ex_type, type) and issubclass(ex_type, cls):
                                        return True
                                    tagged = getattr(ex, 'el_pytype', None)
                                    if tagged is not None and isinstance(tagged, type) and issubclass(tagged, cls):
                                        return True
                                    return False
                                if isinstance(cls, ExceptionClass):
                                    if isinstance(ex_type, ExceptionClass) and ex_type.name == cls.name:
                                        return True
                                    py_builtin = __builtins__.get(cls.name) if isinstance(__builtins__, dict) else getattr(__builtins__, cls.name, None)
                                    if isinstance(py_builtin, type) and issubclass(py_builtin, BaseException) and isinstance(ex, py_builtin):
                                        return True
                                    return False
                                if isinstance(cls, ELClass):
                                    return _exc_matches_elclass(ex, cls)
                                return False
                            matched, remaining = _split_except_star_children(unhandled, _match_ex)
                            if matched:
                                sub_group = ELExceptionGroup(group_message, matched)
                                if var_name:
                                    self.env.assign(var_name, sub_group)
                                prev_handler_current = self.current_exception
                                prev_handler_raw = getattr(self, '_current_raw_exception', None)
                                self.current_exception = sub_group
                                self._current_raw_exception = None
                                try:
                                    await self.exec_block_async(block, self.env)
                                except BaseException as handler_exc:
                                    if not isinstance(handler_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                                        self._attach_implicit_context(handler_exc, self.current_exception)
                                        pending_exc = handler_exc
                                    raise
                                finally:
                                    self._unbind_except_target(self.env, var_name)
                                    self.current_exception = prev_handler_current
                                    self._current_raw_exception = prev_handler_raw
                                self.env = saved_env
                                unhandled = remaining
                        if unhandled:
                            if len(unhandled) == len(raw_unhandled):
                                pending_exc = py_exc
                                raise py_exc
                            remaining_group = ELExceptionGroup(group_message, unhandled)
                            pending_exc = UserExceptionEL(remaining_group)
                            raise pending_exc
                    except BaseException as base_exc:
                        if not isinstance(base_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                            pending_exc = base_exc
                        raise
                    finally:
                        if pending_exc is not None:
                            if isinstance(pending_exc, UserExceptionEL):
                                self.current_exception = pending_exc.value
                                self._current_raw_exception = None
                            else:
                                self.current_exception = None
                                self._current_raw_exception = pending_exc
                        else:
                            self.current_exception = prev_current_exception
                            self._current_raw_exception = prev_raw_exception
                        try:
                            if stmt.finally_block is not None:
                                try:
                                    await self.exec_block_async(stmt.finally_block, self.env)
                                    self.env = saved_env
                                except BaseException as fin_exc:
                                    active_fin = self.current_exception
                                    if active_fin is None:
                                        active_fin = getattr(self, '_current_raw_exception', None)
                                    self._attach_implicit_context(fin_exc, active_fin)
                                    raise
                        finally:
                            self.current_exception = prev_current_exception
                            self._current_raw_exception = prev_raw_exception
                    return
                # Handle try/except in async context. Regression note:
                # this used to treat every `except` clause as an
                # unconditional catch-all (no type matching at all - a
                # comment here literally said "simplified for now"), and
                # never unwrapped an EL exception's dict down to its
                # .value the way the sync TryExcept does. Now shares the
                # exact same matching rules via
                # _match_el_exception_handler/_match_py_exception_handler.
                pending_exc = None
                try:
                    try:
                        await self.exec_block_async(stmt.try_block, self.env)
                        self.env = saved_env
                    except (ReturnSignal, BreakSignal, ContinueSignal):
                        self.env = saved_env
                        raise
                    except UserExceptionEL as ue:
                        self.env = saved_env
                        exc_obj = ue.value
                        prev_active = prev_current_exception
                        if prev_active is None:
                            prev_active = prev_raw_exception
                        self._attach_implicit_context(exc_obj, prev_active)
                        self.current_exception = exc_obj
                        prev_handler_raw = getattr(self, '_current_raw_exception', None)
                        self._current_raw_exception = None
                        try:
                            matched = self._match_el_exception_handler(exc_obj, stmt.handlers)
                            if matched is None:
                                pending_exc = ue
                                raise
                            var_name, bind_value, block = matched
                            if var_name:
                                self.env.assign(var_name, bind_value)
                            try:
                                await self.exec_block_async(block, self.env)
                            except BaseException as handler_exc:
                                if not isinstance(handler_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                                    self._attach_implicit_context(handler_exc, self.current_exception)
                                    pending_exc = handler_exc
                                raise
                            finally:
                                self._unbind_except_target(self.env, var_name)
                            self.env = saved_env
                        finally:
                            self._current_raw_exception = prev_handler_raw
                    except BaseException as py_exc:
                        # Must be BaseException, not Exception: a raw
                        # asyncio.CancelledError (BaseException since
                        # Python 3.8) or a KeyboardInterrupt/SystemExit/
                        # GeneratorExit raised from EL code is itself a
                        # BaseException, not an Exception - matching real
                        # Python, where a bare `except:` (type_name is
                        # None, handled by _match_py_exception_handler
                        # below) catches it but a typed `except
                        # Exception:` does not (that distinction is made
                        # by the isinstance check inside the matcher, not
                        # here).
                        if isinstance(py_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                            raise
                        self.env = saved_env
                        prev_raw_exc = getattr(self, '_current_raw_exception', None)
                        prev_curr_exc = self.current_exception
                        prev_active = prev_current_exception
                        if prev_active is None:
                            prev_active = prev_raw_exception
                        self._attach_implicit_context(py_exc, prev_active)
                        self.current_exception = None
                        self._current_raw_exception = py_exc
                        try:
                            matched = self._match_py_exception_handler(py_exc, stmt.handlers)
                            if matched is None:
                                pending_exc = py_exc
                                raise
                            var_name, bind_value, block = matched
                            if var_name:
                                self.env.assign(var_name, bind_value)
                            try:
                                await self.exec_block_async(block, self.env)
                                self.env = saved_env
                            except BaseException as handler_exc:
                                if not isinstance(handler_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                                    self._attach_implicit_context(handler_exc, self._current_raw_exception)
                                    pending_exc = handler_exc
                                raise
                            finally:
                                self._unbind_except_target(self.env, var_name)
                        finally:
                            self._current_raw_exception = prev_raw_exc
                            self.current_exception = prev_curr_exc
                    except BaseException as base_exc:
                        if not isinstance(base_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                            pending_exc = base_exc
                        raise
                    else:
                        # Exceptions raised here are NOT caught by the
                        # handlers above, matching Python's semantics.
                        if stmt.else_block is not None:
                            try:
                                await self.exec_block_async(stmt.else_block, self.env)
                                self.env = saved_env
                            except BaseException as else_exc:
                                if not isinstance(else_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                                    pending_exc = else_exc
                                raise
                finally:
                    if pending_exc is not None:
                        if isinstance(pending_exc, UserExceptionEL):
                            self.current_exception = pending_exc.value
                            self._current_raw_exception = None
                        else:
                            self.current_exception = None
                            self._current_raw_exception = pending_exc
                    else:
                        self.current_exception = prev_current_exception
                        self._current_raw_exception = prev_raw_exception
                    try:
                        if stmt.finally_block is not None:
                            try:
                                await self.exec_block_async(stmt.finally_block, self.env)
                                self.env = saved_env
                            except BaseException as fin_exc:
                                active_fin = self.current_exception
                                if active_fin is None:
                                    active_fin = getattr(self, '_current_raw_exception', None)
                                self._attach_implicit_context(fin_exc, active_fin)
                                raise
                    finally:
                        self.current_exception = prev_current_exception
                        self._current_raw_exception = prev_raw_exception
                return

            # Handle async for loops
            if isinstance(stmt, For) and stmt.is_async:
                aiter_obj = await self.eval_expr_async(stmt.iterable)
                # Restore environment after await
                self.env = saved_env

                # Check if object has __aiter__ method
                async_iter = _resolve_aiter(self, aiter_obj)
                if async_iter is None:
                    raise _async_iteration_type_error(aiter_obj)

                # Iterate using __anext__
                broke = False
                while True:
                    try:
                        if hasattr(async_iter, '__anext__'):
                            val = await cast(Any, async_iter).__anext__()
                            # Restore environment after await
                            self.env = saved_env
                        else:
                            raise RuntimeErrorEL(
                                f"Async iterator does not have __anext__ method",
                                getattr(stmt, 'line', None)
                            )

                        loop_env = Env(self.env, is_block_scope=True)
                        # Handle tuple unpacking in loop variable
                        if isinstance(stmt.var, str):
                            loop_env.assign(stmt.var, val)
                        else:
                            # Pattern unpacking (tuple with potential star patterns)
                            prev_env = self.env
                            self.env = loop_env
                            try:
                                self._bind_pattern(stmt.var, val)
                            finally:
                                self.env = prev_env
                        try:
                            await self.exec_block_async(stmt.body, loop_env)
                            # Restore environment after await
                            self.env = saved_env
                        except ContinueSignal:
                            continue
                        except BreakSignal:
                            broke = True
                            break
                    except StopAsyncIteration:
                        break
                if not broke and stmt.else_body is not None:
                    await self.exec_block_async(stmt.else_body, self.env)
                    self.env = saved_env
                return

            # Handle regular (sync) for loops in async context
            # Need to use async expression evaluation for any await expressions in the loop
            if isinstance(stmt, For) and not stmt.is_async:
                iterable = await self.eval_expr_async(stmt.iterable)
                # Restore environment after await
                self.env = saved_env

                loop_env = Env(self.env, is_block_scope=True)
                broke = False
                for val in iterable:
                    # Handle tuple unpacking in loop variable
                    if isinstance(stmt.var, str):
                        loop_env.assign(stmt.var, val)
                    else:
                        # Pattern unpacking (tuple with potential star patterns)
                        prev_env = self.env
                        self.env = loop_env
                        try:
                            self._bind_pattern(stmt.var, val)
                        finally:
                            self.env = prev_env
                    try:
                        await self.exec_block_async(stmt.body, loop_env)
                        # Restore environment after await
                        self.env = saved_env
                    except ContinueSignal:
                        continue
                    except BreakSignal:
                        broke = True
                        break
                if not broke and stmt.else_body is not None:
                    await self.exec_block_async(stmt.else_body, self.env)
                    self.env = saved_env
                return

            # Handle async with context managers
            if isinstance(stmt, With) and stmt.is_async:
                mgr = await self.eval_expr_async(stmt.expr)
                # Restore environment after await
                self.env = saved_env

                # Resolve __aenter__ and __aexit__ from the manager
                def _get_attr(obj, name: str):
                    # Import PythonObject here to avoid circular import
                    from .ffi import PythonObject

                    # Check EL objects first
                    if isinstance(obj, ELInstance):
                        return obj.get_attr(name, _type_only=True)
                    elif isinstance(obj, ELClass):
                        return obj.get_attr(name)
                    elif isinstance(obj, PythonObject):
                        # Python objects wrapped by FFI
                        return obj.get_attr(name)
                    elif isinstance(obj, dict):
                        if name in obj:
                            return obj[name]
                        raise RuntimeErrorEL(f"Dict does not have '{name}' attribute")
                    # Check raw Python objects (for FFI)
                    elif hasattr(obj, name):
                        return getattr(obj, name)
                    else:
                        raise _async_context_manager_type_error(obj)

                try:
                    aenter_fn = _get_attr(mgr, '__aenter__')
                    aexit_fn = _get_attr(mgr, '__aexit__')
                except RuntimeErrorEL:
                    raise

                # Import PythonMethod for type checking
                from .ffi import PythonMethod

                # Call __aenter__ (should return a coroutine)
                if isinstance(aenter_fn, AsyncFunction):
                    enter_coro = aenter_fn(self, [])
                    enter_val = await enter_coro
                    # Restore environment after await
                    self.env = saved_env
                elif isinstance(aenter_fn, PythonMethod):
                    # Python method - call with interp and args
                    enter_coro = aenter_fn(self, [])
                    enter_val = await enter_coro
                    # Restore environment after await
                    self.env = saved_env
                elif callable(aenter_fn):
                    enter_coro = cast(Any, aenter_fn)()
                    enter_val = await cast(Any, enter_coro)
                    # Restore environment after await
                    self.env = saved_env
                else:
                    raise _not_callable_type_error(aenter_fn)

                # Bind the variable in current environment
                if stmt.var is not None:
                    if isinstance(stmt.var, str):
                        self.env.assign(stmt.var, enter_val)
                    else:
                        self._bind_pattern(stmt.var, enter_val)

                try:
                    await self.exec_block_async(stmt.body, self.env)
                    # Restore environment after await
                    self.env = saved_env
                except UserExceptionEL as ue:
                    # On EL exception, pass the exception info to __aexit__
                    # Python's __aexit__ expects (exc_type, exc_val, exc_tb)
                    exc_info = [_exc_type_of(ue.value), ue.value, None]
                    if isinstance(aexit_fn, AsyncFunction):
                        exit_coro = aexit_fn(self, exc_info)
                        res = await exit_coro
                        # Restore environment after await
                        self.env = saved_env
                    elif isinstance(aexit_fn, PythonMethod):
                        # Python method - call with 3 args
                        exit_coro = aexit_fn(self, exc_info)
                        res = await exit_coro
                        # Restore environment after await
                        self.env = saved_env
                    elif callable(aexit_fn):
                        exit_coro = cast(Any, aexit_fn)(*exc_info)
                        res = await cast(Any, exit_coro)
                        # Restore environment after await
                        self.env = saved_env
                    else:
                        raise _not_callable_type_error(aexit_fn)

                    if self.truthy(res):
                        return
                    raise
                except (ReturnSignal, BreakSignal, ContinueSignal):
                    # Ensure __aexit__(None, None, None) is called
                    if isinstance(aexit_fn, AsyncFunction):
                        await aexit_fn(self, [None, None, None])
                        # Restore environment after await
                        self.env = saved_env
                    elif isinstance(aexit_fn, PythonMethod):
                        await aexit_fn(self, [None, None, None])
                        # Restore environment after await
                        self.env = saved_env
                    elif callable(aexit_fn):
                        await cast(Any, aexit_fn)(None, None, None)
                        # Restore environment after await
                        self.env = saved_env
                    else:
                        raise _not_callable_type_error(aexit_fn)
                    raise
                except BaseException as py_exc:
                    # Raw Python exceptions (e.g. 1/0 raising
                    # RuntimeErrorEL, FFI errors) are not UserExceptionEL,
                    # so without this branch __aexit__ was never called at
                    # all - unlike the sync With, which handles this. Must
                    # be BaseException, not Exception: asyncio.CancelledError
                    # and KeyboardInterrupt/SystemExit/GeneratorExit are
                    # BaseException, not Exception, since Python 3.8 - a
                    # real asyncio.timeout()'s __aexit__ relies on seeing
                    # the CancelledError here to convert it into a
                    # TimeoutError when its deadline has passed.
                    exc_info = [type(py_exc), py_exc, None]
                    if isinstance(aexit_fn, AsyncFunction):
                        exit_coro = aexit_fn(self, exc_info)
                        res = await exit_coro
                        self.env = saved_env
                    elif isinstance(aexit_fn, PythonMethod):
                        exit_coro = aexit_fn(self, exc_info)
                        res = await exit_coro
                        self.env = saved_env
                    elif callable(aexit_fn):
                        exit_coro = cast(Any, aexit_fn)(*exc_info)
                        res = await cast(Any, exit_coro)
                        self.env = saved_env
                    else:
                        raise _not_callable_type_error(aexit_fn)

                    if self.truthy(res):
                        return
                    raise
                else:
                    # Normal path
                    if isinstance(aexit_fn, AsyncFunction):
                        await aexit_fn(self, [None, None, None])
                        # Restore environment after await
                        self.env = saved_env
                    elif isinstance(aexit_fn, PythonMethod):
                        await aexit_fn(self, [None, None, None])
                        # Restore environment after await
                        self.env = saved_env
                    elif callable(aexit_fn):
                        await cast(Any, aexit_fn)(None, None, None)
                        # Restore environment after await
                        self.env = saved_env
                    else:
                        raise _not_callable_type_error(aexit_fn)
                return

            # Handle if/elif/else in async context - without this,
            # `if await f():` fell through to the sync exec_stmt below,
            # which evaluates the condition with the sync eval_expr and
            # hits its "must use async execution path" guard whenever
            # the condition itself contains a direct `await`.
            if isinstance(stmt, If):
                cond_val = await self.eval_expr_async(stmt.cond)
                self.env = saved_env
                if self.truthy(cond_val):
                    await self.exec_block_async(stmt.then_branch, self.env)
                else:
                    executed = False
                    for cond, block in stmt.elifs:
                        cond_val = await self.eval_expr_async(cond)
                        self.env = saved_env
                        if self.truthy(cond_val):
                            await self.exec_block_async(block, self.env)
                            executed = True
                            break
                    if not executed and stmt.else_branch:
                        await self.exec_block_async(stmt.else_branch, self.env)
                return

            # Handle a handful of other statements whose head expression
            # may itself contain a direct `await` - e.g.
            # `a, b = await get_pair()`, `raise await make_error()`,
            # `x: int = await get_value()`, `del d[await get_key()]` -
            # by resolving that expression asynchronously first, then
            # delegating to the sync exec_stmt with it already spliced
            # in as a Literal (dataclasses.replace), rather than
            # duplicating each statement's full logic here.
            from dataclasses import replace as _dc_replace
            if isinstance(stmt, DestructureAssign):
                val = await self.eval_expr_async(stmt.value)
                self.env = saved_env
                self.exec_stmt(_dc_replace(stmt, value=Literal(val)))
                return
            if isinstance(stmt, DestructureAssignNested):
                val = await self.eval_expr_async(stmt.value)
                self.env = saved_env
                self.exec_stmt(_dc_replace(stmt, value=Literal(val)))
                return
            if isinstance(stmt, AnnAssign) and stmt.value is not None:
                val = await self.eval_expr_async(stmt.value)
                self.env = saved_env
                self.exec_stmt(_dc_replace(stmt, value=Literal(val)))
                return
            if isinstance(stmt, DelStmt):
                from .ast_nodes import Index as _DelIndex, SliceExpr as _DelSlice, Binary as _DelBinary
                _dt = stmt.target
                if isinstance(_dt, _DelIndex):
                    _seq_val = await self.eval_expr_async(_dt.sequence)
                    self.env = saved_env
                    _idx_val = await self.eval_expr_async(_dt.index)
                    self.env = saved_env
                    new_target = _DelIndex(Literal(_seq_val), Literal(_idx_val))
                elif isinstance(_dt, _DelSlice):
                    _seq_val = await self.eval_expr_async(_dt.sequence)
                    self.env = saved_env
                    _st = (await self.eval_expr_async(_dt.start)) if _dt.start is not None else None
                    self.env = saved_env
                    _en = (await self.eval_expr_async(_dt.end)) if _dt.end is not None else None
                    self.env = saved_env
                    _sp = (await self.eval_expr_async(_dt.step)) if _dt.step is not None else None
                    self.env = saved_env
                    new_target = _DelSlice(
                        Literal(_seq_val),
                        Literal(_st) if _dt.start is not None else None,
                        Literal(_en) if _dt.end is not None else None,
                        Literal(_sp) if _dt.step is not None else None,
                    )
                elif isinstance(_dt, _DelBinary) and _dt.op == 'attr':
                    _obj_val = await self.eval_expr_async(_dt.left)
                    self.env = saved_env
                    new_target = _DelBinary(Literal(_obj_val), 'attr', _dt.right)
                else:
                    new_target = await self._resolve_direct_await(_dt, saved_env)
                self.exec_stmt(_dc_replace(stmt, target=new_target))
                return
            if isinstance(stmt, RaiseStmt):
                if stmt.expr is not None:
                    _raised_val = await self.eval_expr_async(stmt.expr)
                    self.env = saved_env
                    new_expr = Literal(_raised_val)
                else:
                    new_expr = None
                if stmt.cause is not None:
                    _cause_val = await self.eval_expr_async(stmt.cause)
                    self.env = saved_env
                    new_cause = Literal(_cause_val)
                else:
                    new_cause = None
                self.exec_stmt(_dc_replace(stmt, expr=new_expr, cause=new_cause))
                return
            from .ast_nodes import AttrAssign as _AttrAssign, IndexAssign as _IndexAssign
            if isinstance(stmt, _AttrAssign):
                # Full async evaluation: the target object and the value
                # may be arbitrary expressions containing awaits (e.g.
                # `b.x += await f()`, whose value is a Binary with a
                # nested await, not a bare Await).
                _obj_val = await self.eval_expr_async(stmt.obj)
                self.env = saved_env
                _val = await self.eval_expr_async(stmt.value)
                self.env = saved_env
                self.exec_stmt(_dc_replace(stmt, obj=Literal(_obj_val), value=Literal(_val)))
                return
            if isinstance(stmt, _IndexAssign):
                _seq_val = await self.eval_expr_async(stmt.sequence)
                self.env = saved_env
                if isinstance(stmt.index, SliceExpr):
                    _st = (await self.eval_expr_async(stmt.index.start)) if stmt.index.start is not None else None
                    self.env = saved_env
                    _en = (await self.eval_expr_async(stmt.index.end)) if stmt.index.end is not None else None
                    self.env = saved_env
                    _sp = (await self.eval_expr_async(stmt.index.step)) if stmt.index.step is not None else None
                    self.env = saved_env
                    new_index = _dc_replace(
                        stmt.index,
                        sequence=Literal(_seq_val),
                        start=Literal(_st) if stmt.index.start is not None else None,
                        end=Literal(_en) if stmt.index.end is not None else None,
                        step=Literal(_sp) if stmt.index.step is not None else None,
                    )
                else:
                    _idx_val = await self.eval_expr_async(stmt.index)
                    self.env = saved_env
                    new_index = Literal(_idx_val)
                _val = await self.eval_expr_async(stmt.value)
                self.env = saved_env
                self.exec_stmt(_dc_replace(stmt, sequence=Literal(_seq_val), index=new_index, value=Literal(_val)))
                return

            # Handle assert statements in async context - without this,
            # `assert await f()` fell through to the sync exec_stmt
            # below and crashed on its unresolved await.
            if isinstance(stmt, AssertStmt):
                cond = await self.eval_expr_async(stmt.expr)
                self.env = saved_env
                if not self.truthy(cond):
                    msg = (await self.eval_expr_async(stmt.message)) if stmt.message is not None else ""
                    self.env = saved_env
                    exc = RuntimeErrorEL(str(msg), getattr(stmt, 'line', None))
                    exc.el_pytype = AssertionError
                    exc._original_message = str(msg)
                    raise exc
                return

            # Handle match statements in async context - without this,
            # `match await f():` fell through to the sync exec_stmt
            # below and crashed on its subject's unresolved await.
            if isinstance(stmt, Match):
                value = await self.eval_expr_async(stmt.expr)
                self.env = saved_env
                for case in stmt.cases:
                    bindings = {}
                    if self._match_pattern(case.pattern, value, self.env, bindings):
                        for _name, _val in bindings.items():
                            self.env.assign(_name, _val)
                        if case.guard is not None:
                            guard_val = await self.eval_expr_async(case.guard)
                            self.env = saved_env
                            for _name, _val in bindings.items():
                                self.env.assign(_name, _val)
                            if not self.truthy(guard_val):
                                continue
                        await self.exec_block_async(case.body, self.env)
                        break
                return

            # Handle while loops in async context
            if isinstance(stmt, While):
                broke = False
                while self.truthy(await self.eval_expr_async(stmt.cond)):
                    # Restore environment after await
                    self.env = saved_env
                    try:
                        await self.exec_block_async(stmt.body, self.env)
                        # Restore environment after await
                        self.env = saved_env
                    except ContinueSignal:
                        continue
                    except BreakSignal:
                        broke = True
                        break
                if not broke and stmt.else_body is not None:
                    await self.exec_block_async(stmt.else_body, self.env)
                    self.env = saved_env
                return

            # Handle synchronous `with` statements inside async functions -
            # the body may itself contain `await`, so it must run through
            # exec_block_async. Without this, a sync `with` fell through to
            # exec_stmt below and crashed on any await in its body.
            if isinstance(stmt, With) and not stmt.is_async:
                mgr = await self.eval_expr_async(stmt.expr)
                self.env = saved_env

                def _get_attr(obj, name: str):
                    if isinstance(obj, ELInstance):
                        return obj.get_attr(name, _type_only=True)
                    if isinstance(obj, ELClass):
                        return obj.get_attr(name)
                    if isinstance(obj, dict):
                        if name in obj:
                            return obj[name]
                    from .ffi import PythonObject as _WithPyObj
                    if isinstance(obj, _WithPyObj):
                        return obj.get_attr(name)
                    if hasattr(obj, name):
                        return getattr(obj, name)
                    raise _context_manager_type_error(obj)

                def _needs_three_arg_exit(raw_py_callable):
                    try:
                        import inspect as _inspect
                        return len(_inspect.signature(raw_py_callable).parameters) >= 3
                    except (TypeError, ValueError):
                        return True

                def _call_cm_fn(fn, args, is_exit=False):
                    from .ffi import PythonMethod as _WithPyMethod, PythonFunction as _WithPyFunc
                    if isinstance(fn, _WithPyMethod):
                        if is_exit and _needs_three_arg_exit(fn.py_method):
                            exc_value = args[0] if args else None
                            exc_type = _exc_type_of(exc_value) if exc_value is not None else None
                            return fn(self, [exc_type, exc_value, None])
                        return fn(self, args)
                    if isinstance(fn, _WithPyFunc):
                        # A PythonFunction-wrapped callable (e.g. a
                        # callable Python object like sqlite3.Connection
                        # used as `with con:`) takes EL's (interp, args)
                        # convention, not `fn(*args)` - previously hit the
                        # generic `callable(fn)` branch below and raised
                        # "PythonFunction.__call__() missing 2 required
                        # positional arguments: 'interp' and 'args'".
                        if is_exit and _needs_three_arg_exit(fn.py_func):
                            exc_value = args[0] if args else None
                            exc_type = _exc_type_of(exc_value) if exc_value is not None else None
                            return fn(self, [exc_type, exc_value, None])
                        return fn(self, args)
                    if isinstance(fn, _WithPyMethod):
                        if is_exit and _needs_three_arg_exit(fn.py_method):
                            exc_value = args[0] if args else None
                            exc_type = _exc_type_of(exc_value) if exc_value is not None else None
                            return fn(self, [exc_type, exc_value, None])
                        return fn(self, args)
                    if isinstance(fn, (Function, BuiltinFunction)):
                        if is_exit and isinstance(fn, Function) and (len(fn.params) >= 3 or getattr(fn, 'vararg', None)):
                            exc_value = args[0] if args else None
                            exc_type = _exc_type_of(exc_value) if exc_value is not None else None
                            return fn(self, [exc_type, exc_value, None])
                        return fn(self, args)
                    if callable(fn):
                        if is_exit and _needs_three_arg_exit(fn):
                            exc_value = args[0] if args else None
                            exc_type = _exc_type_of(exc_value) if exc_value is not None else None
                            return fn(exc_type, exc_value, None)
                        return fn(*args)
                    raise _not_callable_type_error(fn)

                try:
                    enter_fn = _get_attr(mgr, '__enter__')
                    exit_fn = _get_attr(mgr, '__exit__')
                except RuntimeErrorEL:
                    raise _context_manager_type_error(mgr)
                enter_val = _call_cm_fn(enter_fn, [])
                if stmt.var is not None:
                    if isinstance(stmt.var, str):
                        self.env.assign(stmt.var, enter_val)
                    else:
                        self._bind_pattern(stmt.var, enter_val)
                try:
                    await self.exec_block_async(stmt.body, self.env)
                    self.env = saved_env
                except UserExceptionEL as ue:
                    self.env = saved_env
                    res = _call_cm_fn(exit_fn, [ue.value], is_exit=True)
                    if self.truthy(res):
                        return
                    raise
                except (ReturnSignal, BreakSignal, ContinueSignal):
                    self.env = saved_env
                    _call_cm_fn(exit_fn, [None], is_exit=True)
                    raise
                except BaseException as py_exc:
                    # Must be BaseException, not Exception:
                    # asyncio.CancelledError and KeyboardInterrupt/
                    # SystemExit/GeneratorExit are BaseException, not
                    # Exception, since Python 3.8 - without this branch a
                    # `with` block's __exit__ never runs when the task
                    # it's in is cancelled while awaiting inside the
                    # block, or when one of those is raised from EL code.
                    self.env = saved_env
                    res = _call_cm_fn(exit_fn, [py_exc], is_exit=True)
                    if self.truthy(res):
                        return
                    raise
                else:
                    _call_cm_fn(exit_fn, [None], is_exit=True)
                return

            # A nested def/async def whose default values, annotations or
            # decorators contain `await` (e.g. `def inner(x=await f()):`
            # inside an async function - legal in Python since those
            # expressions are evaluated in the enclosing async scope at
            # def time). Resolve them asynchronously, then let the sync
            # FuncDef handler build the function from the resolved values.
            if isinstance(stmt, FuncDef):
                _def_exprs = getattr(stmt, '_default_exprs', None) or {}
                _ann_exprs = getattr(stmt, '_annotation_exprs', None) or {}
                _decs = stmt.decorators or []
                if (any(_node_contains_await(v) for v in _def_exprs.values())
                        or any(_node_contains_await(v) for v in _ann_exprs.values())
                        or any(_node_contains_await(d) for d in _decs)):
                    import copy as _copy
                    new_stmt = _copy.copy(stmt)
                    new_defaults = {}
                    for _k, _v in _def_exprs.items():
                        _val = await self.eval_expr_async(_v)
                        self.env = saved_env
                        new_defaults[_k] = Literal(_val)
                    new_stmt._default_exprs = new_defaults
                    new_anns = {}
                    for _k, _v in _ann_exprs.items():
                        _val = await self.eval_expr_async(_v)
                        self.env = saved_env
                        new_anns[_k] = Literal(_val)
                    new_stmt._annotation_exprs = new_anns
                    new_decs = []
                    for _d in _decs:
                        _val = await self.eval_expr_async(_d)
                        self.env = saved_env
                        new_decs.append(Literal(_val))
                    new_stmt.decorators = new_decs
                    self.exec_stmt(new_stmt)
                    return

            # For other statements, delegate to sync version (they don't contain awaits)
            # But we need to handle them properly
            # NOTE: Keep async context flag set so that any await expressions inside
            # (like in for loops) will raise an error directing to use async evaluation
            self.exec_stmt(stmt)
        finally:
            # Always restore environment when leaving this method
            self.env = saved_env

    async def _resolve_direct_await(self, a: Expr, saved_env: "Env") -> Expr:
        """If `a` is itself a direct Await node, evaluate it now and
        return a Literal of its value; otherwise return `a` unchanged.
        Used to make literal collections (list/dict/tuple/set) and call
        arguments safe to hand to the synchronous eval_expr, which
        refuses any Await once already in an async context. Safe here
        (unlike inside a comprehension) because none of these introduce
        a new variable scope the await's own subexpression could depend
        on."""
        if isinstance(a, Await):
            val = await self.eval_expr_async(a)
            self.env = saved_env
            return Literal(val)
        return a

    async def _resolve_async_literal_elem(self, e: Expr, saved_env: "Env") -> Expr:
        """Resolve one element/entry of a list/tuple/set/dict literal fully
        through the async evaluator (so any nested `await`, not just a
        bare top-level one, is resolved before the sync evaluator sees
        the literal). Spread entries (`*expr`, `**expr`) resolve their
        inner expression; bare `*name` tuple-pattern entries are left as
        StarPattern for the sync evaluator's env lookup."""
        if isinstance(e, Spread):
            val = await self.eval_expr_async(e.value)
            self.env = saved_env
            return Spread(Literal(val))
        if isinstance(e, StarPattern):
            return e
        val = await self.eval_expr_async(e)
        self.env = saved_env
        return Literal(val)

    async def eval_expr_async(self, expr: Expr) -> Any:
        """Async version of eval_expr - properly awaits coroutines"""
        from .ast_nodes import Yield, YieldFrom

        # Save environment to protect against concurrent coroutine corruption
        saved_env = self.env

        try:
            if isinstance(expr, Await):
                # Evaluate the expression to get a coroutine or awaitable
                coro = await self.eval_expr_async(expr.expr)
                # Restore environment after await
                self.env = saved_env
                # Check if it's awaitable (coroutine, Future, or other awaitable)
                if not (iscoroutine(coro) or hasattr(coro, '__await__')):
                    raise _await_type_error(coro)
                # We're in async context, so just await it
                result = await coro
                # Restore environment after await
                self.env = saved_env
                return result

            if isinstance(expr, Yield):
                # Evaluate the value to yield (if any)
                value = await self.eval_expr_async(expr.value) if expr.value else None
                # Restore environment after await
                self.env = saved_env
                # Check if we're in a generator context
                if hasattr(self, '_generator_yields') and self._generator_yields is not None:
                    # Collect the yield for later
                    self._generator_yields.append(value)
                    return None  # Yield expressions evaluate to None in collection mode
                else:
                    # Signal the generator to yield this value (old behavior - shouldn't happen)
                    raise YieldSignal(value)

            if isinstance(expr, YieldFrom):
                delegate = await self.eval_expr_async(expr.delegate)
                self.env = saved_env
                if isinstance(delegate, ELInstance):
                    delegate = self._to_iterable(delegate)
                if hasattr(self, '_generator_yields') and self._generator_yields is not None:
                    for val in delegate:
                        self._generator_yields.append(val)
                    return None
                else:
                    raise RuntimeErrorEL("'yield from' outside generator")

            # Handle Binary expressions in async context (for and/or with await)
            if isinstance(expr, Binary):
                from .ast_nodes import Binary as _Binary
                # Handle short-circuit evaluation for 'and' and 'or'
                if expr.op == "and":
                    l = await self.eval_expr_async(expr.left)
                    self.env = saved_env
                    if not self.truthy(l):
                        return l  # Short-circuit: return left if falsy
                    result = await self.eval_expr_async(expr.right)
                    self.env = saved_env
                    return result

                if expr.op == "or":
                    l = await self.eval_expr_async(expr.left)
                    self.env = saved_env
                    if self.truthy(l):
                        return l  # Short-circuit: return left if truthy
                    result = await self.eval_expr_async(expr.right)
                    self.env = saved_env
                    return result

                # For other operators (e.g. `await f() == 0`, or a
                # nested `await f() + 1 == 6`), fully resolve both
                # operands through the async-aware path first - not just
                # a direct Await, but anything that might itself contain
                # one further down (another Binary, a Call, ...) - then
                # apply the operator to the two already-resolved values.
                # Otherwise this would fall back to the sync version,
                # which rejects any unresolved await outright since
                # we're already in an async context.
                new_left = await self.eval_expr_async(expr.left)
                self.env = saved_env
                new_right = await self.eval_expr_async(expr.right)
                self.env = saved_env
                return self.eval_expr(_Binary(Literal(new_left), expr.op, Literal(new_right), getattr(expr, 'aug_op', None)))

            if isinstance(expr, Call):
                # Handle function calls that might return coroutines.
                # The callee itself may need async evaluation (e.g. an
                # attribute access that triggers a property), and so may
                # any argument - `print(await q.get())` is an extremely
                # common idiom, and without this, any argument containing
                # a direct `await` would reach the sync eval_expr below
                # and hit its "must use async execution path" guard.
                cal = await self.eval_expr_async(expr.callee)
                self.env = saved_env

                # Resolve every argument fully through the async evaluator,
                # not just a bare top-level Await - an argument can be an
                # arbitrarily nested expression containing an await deep
                # inside it (e.g. `print(d[await get_key()])`,
                # `print(f"{await g()}")`, `print(x if await c() else y)`).
                # Those nested awaits must be resolved here too, since the
                # sync evaluator below would recursively evaluate them and
                # hit its "must use async execution path" guard. The
                # __STAR_SENTINEL__ placeholder Var entries (used to mark
                # *args positions among positional args) are left as-is
                # - the sync evaluator expects those markers.
                from .ast_nodes import Var as _Var
                async def _resolve_arg_full(a: Expr) -> Expr:
                    if isinstance(a, _Var) and a.name == "__STAR_SENTINEL__":
                        return a
                    val = await self.eval_expr_async(a)
                    self.env = saved_env
                    return Literal(val)

                new_args = [await _resolve_arg_full(a) for a in expr.args]
                new_kw_args = [(k, await _resolve_arg_full(v)) for k, v in expr.kw_args]
                new_star_args = [await _resolve_arg_full(a) for a in expr.star_args]
                new_kw_star_args = [await _resolve_arg_full(a) for a in expr.kw_star_args]
                new_expr = Call(
                    callee=Literal(cal),
                    args=new_args,
                    kw_args=new_kw_args,
                    line=expr.line,
                    star_args=new_star_args,
                    kw_star_args=new_kw_star_args,
                    arg_order=expr.arg_order,
                )
                # Delegate the actual call dispatch (positional/keyword/
                # vararg binding, EL vs. FFI calling convention, etc.) to
                # the sync evaluator - every argument is now await-free.
                result = self.eval_expr(new_expr)
                # If result is a coroutine, return it (caller will await)
                return result

            # Handle async comprehensions
            if isinstance(expr, ListComprehension):
                if expr.is_async or any(clause.is_async for clause in expr.extra_clauses) or _node_contains_await(expr):
                    # Async list comprehension
                    # One shared comprehension scope for all iterations so
                    # closures/lambdas created in the body late-bind to the
                    # loop variable like Python (instead of freezing each
                    # iteration's value in a fresh block scope).
                    comp_env = Env(self.env, is_block_scope=True, is_comp_scope=True)
                    async def run_async_lclauses(idx: int) -> List[Any]:
                        if idx == -1:
                            # Main loop
                            iter_expr_val = await self.eval_expr_async(expr.iterable)

                            # Check if it's an async iterator
                            async_iter = _resolve_aiter(self, iter_expr_val)
                            if async_iter is not None:
                                out: List[Any] = []
                                while True:
                                    try:
                                        val = await cast(Any, async_iter).__anext__()
                                    except StopAsyncIteration:
                                        break

                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, expr.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if expr.condition is not None:
                                            cond_val = await self.eval_expr_async(expr.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if len(expr.extra_clauses) > 0:
                                            nested = await run_async_lclauses(0)
                                            out.extend(nested)
                                        else:
                                            result_val = await self.eval_expr_async(expr.expr)
                                            out.append(result_val)
                                    finally:
                                        self.env = prev_env
                                return out
                            else:
                                # Sync iterator in async context
                                if isinstance(iter_expr_val, ELInstance):

                                    iter_expr_val = self._to_iterable(iter_expr_val)

                                if not hasattr(iter_expr_val, '__iter__'):

                                    raise _iteration_type_error(iter_expr_val)
                                out: List[Any] = []
                                for val in cast(Iterable[Any], iter_expr_val):
                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, expr.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if expr.condition is not None:
                                            cond_val = await self.eval_expr_async(expr.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if len(expr.extra_clauses) > 0:
                                            nested = await run_async_lclauses(0)
                                            out.extend(nested)
                                        else:
                                            result_val = await self.eval_expr_async(expr.expr)
                                            out.append(result_val)
                                    finally:
                                        self.env = prev_env
                                return out
                        else:
                            # Extra clause
                            clause = expr.extra_clauses[idx]
                            iter_expr_val = await self.eval_expr_async(clause.iterable)

                            # Check if async or sync iterator
                            async_iter = _resolve_aiter(self, iter_expr_val) if clause.is_async else None
                            if async_iter is not None:
                                out: List[Any] = []
                                while True:
                                    try:
                                        val = await cast(Any, async_iter).__anext__()
                                    except StopAsyncIteration:
                                        break

                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, clause.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if clause.condition is not None:
                                            cond_val = await self.eval_expr_async(clause.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if idx + 1 < len(expr.extra_clauses):
                                            nested = await run_async_lclauses(idx + 1)
                                            out.extend(nested)
                                        else:
                                            result_val = await self.eval_expr_async(expr.expr)
                                            out.append(result_val)
                                    finally:
                                        self.env = prev_env
                                return out
                            else:
                                # Sync iterator
                                if isinstance(iter_expr_val, ELInstance):

                                    iter_expr_val = self._to_iterable(iter_expr_val)

                                if not hasattr(iter_expr_val, '__iter__'):

                                    raise _iteration_type_error(iter_expr_val)
                                out: List[Any] = []
                                for val in cast(Iterable[Any], iter_expr_val):
                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, clause.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if clause.condition is not None:
                                            cond_val = await self.eval_expr_async(clause.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if idx + 1 < len(expr.extra_clauses):
                                            nested = await run_async_lclauses(idx + 1)
                                            out.extend(nested)
                                        else:
                                            result_val = await self.eval_expr_async(expr.expr)
                                            out.append(result_val)
                                    finally:
                                        self.env = prev_env
                                return out

                    result = await run_async_lclauses(-1)
                    return result

            if isinstance(expr, DictComprehension):
                if expr.is_async or any(clause.is_async for clause in expr.extra_clauses) or _node_contains_await(expr):
                    # Async dict comprehension
                    comp_env = Env(self.env, is_block_scope=True, is_comp_scope=True)
                    async def run_async_dclauses(idx: int) -> Dict[Any, Any]:
                        if idx == -1:
                            # Main loop
                            iter_expr_val = await self.eval_expr_async(expr.iterable)

                            # Check if it's an async iterator
                            async_iter = _resolve_aiter(self, iter_expr_val)
                            if async_iter is not None:
                                out: Dict[Any, Any] = {}
                                while True:
                                    try:
                                        val = await cast(Any, async_iter).__anext__()
                                    except StopAsyncIteration:
                                        break

                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, expr.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if expr.condition is not None:
                                            cond_val = await self.eval_expr_async(expr.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if len(expr.extra_clauses) > 0:
                                            nested = await run_async_dclauses(0)
                                            out.update(nested)
                                        else:
                                            key = await self.eval_expr_async(expr.key)
                                            value = await self.eval_expr_async(expr.value)
                                            out[key] = value
                                    finally:
                                        self.env = prev_env
                                return out
                            else:
                                # Sync iterator in async context
                                if isinstance(iter_expr_val, ELInstance):

                                    iter_expr_val = self._to_iterable(iter_expr_val)

                                if not hasattr(iter_expr_val, '__iter__'):

                                    raise _iteration_type_error(iter_expr_val)
                                out: Dict[Any, Any] = {}
                                for val in cast(Iterable[Any], iter_expr_val):
                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, expr.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if expr.condition is not None:
                                            cond_val = await self.eval_expr_async(expr.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if len(expr.extra_clauses) > 0:
                                            nested = await run_async_dclauses(0)
                                            out.update(nested)
                                        else:
                                            key = await self.eval_expr_async(expr.key)
                                            value = await self.eval_expr_async(expr.value)
                                            out[key] = value
                                    finally:
                                        self.env = prev_env
                                return out
                        else:
                            # Extra clause
                            clause = expr.extra_clauses[idx]
                            iter_expr_val = await self.eval_expr_async(clause.iterable)

                            # Check if async or sync iterator
                            async_iter = _resolve_aiter(self, iter_expr_val) if clause.is_async else None
                            if async_iter is not None:
                                out: Dict[Any, Any] = {}
                                while True:
                                    try:
                                        val = await cast(Any, async_iter).__anext__()
                                    except StopAsyncIteration:
                                        break

                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, clause.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if clause.condition is not None:
                                            cond_val = await self.eval_expr_async(clause.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if idx + 1 < len(expr.extra_clauses):
                                            nested = await run_async_dclauses(idx + 1)
                                            out.update(nested)
                                        else:
                                            key = await self.eval_expr_async(expr.key)
                                            value = await self.eval_expr_async(expr.value)
                                            out[key] = value
                                    finally:
                                        self.env = prev_env
                                return out
                            else:
                                # Sync iterator
                                if isinstance(iter_expr_val, ELInstance):

                                    iter_expr_val = self._to_iterable(iter_expr_val)

                                if not hasattr(iter_expr_val, '__iter__'):

                                    raise _iteration_type_error(iter_expr_val)
                                out: Dict[Any, Any] = {}
                                for val in cast(Iterable[Any], iter_expr_val):
                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, clause.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if clause.condition is not None:
                                            cond_val = await self.eval_expr_async(clause.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if idx + 1 < len(expr.extra_clauses):
                                            nested = await run_async_dclauses(idx + 1)
                                            out.update(nested)
                                        else:
                                            key = await self.eval_expr_async(expr.key)
                                            value = await self.eval_expr_async(expr.value)
                                            out[key] = value
                                    finally:
                                        self.env = prev_env
                                return out

                    result = await run_async_dclauses(-1)
                    return result

            if isinstance(expr, SetComprehension):
                if expr.is_async or any(clause.is_async for clause in expr.extra_clauses) or _node_contains_await(expr):
                    # Async set comprehension
                    comp_env = Env(self.env, is_block_scope=True, is_comp_scope=True)
                    async def run_async_sclauses(idx: int) -> set[Any]:
                        if idx == -1:
                            # Main loop
                            iter_expr_val = await self.eval_expr_async(expr.iterable)

                            # Check if it's an async iterator
                            async_iter = _resolve_aiter(self, iter_expr_val)
                            if async_iter is not None:
                                out: set[Any] = set()
                                while True:
                                    try:
                                        val = await cast(Any, async_iter).__anext__()
                                    except StopAsyncIteration:
                                        break

                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, expr.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if expr.condition is not None:
                                            cond_val = await self.eval_expr_async(expr.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if len(expr.extra_clauses) > 0:
                                            nested = await run_async_sclauses(0)
                                            out |= nested
                                        else:
                                            result_val = await self.eval_expr_async(expr.expr)
                                            out.add(result_val)
                                    finally:
                                        self.env = prev_env
                                return out
                            else:
                                # Sync iterator in async context
                                if isinstance(iter_expr_val, ELInstance):

                                    iter_expr_val = self._to_iterable(iter_expr_val)

                                if not hasattr(iter_expr_val, '__iter__'):

                                    raise _iteration_type_error(iter_expr_val)
                                out: set[Any] = set()
                                for val in cast(Iterable[Any], iter_expr_val):
                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, expr.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if expr.condition is not None:
                                            cond_val = await self.eval_expr_async(expr.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if len(expr.extra_clauses) > 0:
                                            nested = await run_async_sclauses(0)
                                            out |= nested
                                        else:
                                            result_val = await self.eval_expr_async(expr.expr)
                                            out.add(result_val)
                                    finally:
                                        self.env = prev_env
                                return out
                        else:
                            # Extra clause
                            clause = expr.extra_clauses[idx]
                            iter_expr_val = await self.eval_expr_async(clause.iterable)

                            # Check if async or sync iterator
                            async_iter = _resolve_aiter(self, iter_expr_val) if clause.is_async else None
                            if async_iter is not None:
                                out: set[Any] = set()
                                while True:
                                    try:
                                        val = await cast(Any, async_iter).__anext__()
                                    except StopAsyncIteration:
                                        break

                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, clause.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if clause.condition is not None:
                                            cond_val = await self.eval_expr_async(clause.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if idx + 1 < len(expr.extra_clauses):
                                            nested = await run_async_sclauses(idx + 1)
                                            out |= nested
                                        else:
                                            result_val = await self.eval_expr_async(expr.expr)
                                            out.add(result_val)
                                    finally:
                                        self.env = prev_env
                                return out
                            else:
                                # Sync iterator
                                if isinstance(iter_expr_val, ELInstance):

                                    iter_expr_val = self._to_iterable(iter_expr_val)

                                if not hasattr(iter_expr_val, '__iter__'):

                                    raise _iteration_type_error(iter_expr_val)
                                out: set[Any] = set()
                                for val in cast(Iterable[Any], iter_expr_val):
                                    loop_env = comp_env
                                    self._define_comp_var(loop_env, clause.var, val)
                                    prev_env = self.env
                                    try:
                                        self.env = loop_env
                                        if clause.condition is not None:
                                            cond_val = await self.eval_expr_async(clause.condition)
                                            if not self.truthy(cond_val):
                                                continue
                                        if idx + 1 < len(expr.extra_clauses):
                                            nested = await run_async_sclauses(idx + 1)
                                            out |= nested
                                        else:
                                            result_val = await self.eval_expr_async(expr.expr)
                                            out.add(result_val)
                                    finally:
                                        self.env = prev_env
                                return out

                    result = await run_async_sclauses(-1)
                    return result

            # Literal collections (not comprehensions - these don't
            # introduce a new variable scope, so hoisting a direct
            # `await` element out ahead of the sync evaluator is safe):
            # `[await f(), 1]`, `(await f(), await g())`, `{await f()}`,
            # `{"a": await f()}`.
            if isinstance(expr, ListLiteral):
                new_elements = [await self._resolve_async_literal_elem(e, saved_env) for e in expr.elements]
                return self.eval_expr(ListLiteral(elements=new_elements))
            if isinstance(expr, TupleLiteral):
                new_elements = [await self._resolve_async_literal_elem(e, saved_env) for e in expr.elements]
                return self.eval_expr(TupleLiteral(elements=new_elements))
            if isinstance(expr, SetLiteral):
                new_elements = [await self._resolve_async_literal_elem(e, saved_env) for e in expr.elements]
                return self.eval_expr(SetLiteral(elements=new_elements))
            if isinstance(expr, DictLiteral):
                new_entries = []
                for k, v in expr.entries:
                    if k is None:
                        val = await self.eval_expr_async(v)
                        self.env = saved_env
                        new_entries.append((None, Literal(val)))
                    else:
                        kval = await self.eval_expr_async(k)
                        self.env = saved_env
                        vval = await self.eval_expr_async(v)
                        self.env = saved_env
                        new_entries.append((Literal(kval), Literal(vval)))
                return self.eval_expr(DictLiteral(entries=new_entries))

            # Subscript reads / slices whose sequence or index contains a
            # direct `await` - e.g. `d[await get_key()]` or
            # `lst[await a():await b()]`.
            if isinstance(expr, Index):
                seq_val = await self.eval_expr_async(expr.sequence)
                self.env = saved_env
                idx_val = await self.eval_expr_async(expr.index)
                self.env = saved_env
                return self.eval_expr(Index(Literal(seq_val), Literal(idx_val)))
            if isinstance(expr, SliceExpr):
                seq_val = await self.eval_expr_async(expr.sequence)
                self.env = saved_env
                start_val = (await self.eval_expr_async(expr.start)) if expr.start is not None else None
                self.env = saved_env
                end_val = (await self.eval_expr_async(expr.end)) if expr.end is not None else None
                self.env = saved_env
                step_val = (await self.eval_expr_async(expr.step)) if expr.step is not None else None
                self.env = saved_env
                return self.eval_expr(SliceExpr(
                    Literal(seq_val),
                    Literal(start_val) if expr.start is not None else None,
                    Literal(end_val) if expr.end is not None else None,
                    Literal(step_val) if expr.step is not None else None,
                ))

            # Unary ops (`not await f()`, `-await f()`, ...).
            from .ast_nodes import Unary as _Unary, ConditionalExpr as _CondExpr
            if isinstance(expr, _Unary):
                right_val = await self.eval_expr_async(expr.right)
                self.env = saved_env
                return self.eval_expr(_Unary(expr.op, Literal(right_val)))

            # Ternary conditionals: `x if await cond() else y`.
            if isinstance(expr, _CondExpr):
                cond_val = await self.eval_expr_async(expr.condition)
                self.env = saved_env
                if self.truthy(cond_val):
                    return await self.eval_expr_async(expr.true_value)
                return await self.eval_expr_async(expr.false_value)

            # f-strings with `await` inside a replacement field.
            if isinstance(expr, InterpString):
                from dataclasses import replace as _dc_replace
                new_parts = []
                for part in expr.parts:
                    if isinstance(part, FormattedValue):
                        val = await self.eval_expr_async(part.value)
                        self.env = saved_env
                        new_parts.append(_dc_replace(part, value=Literal(val)))
                    else:
                        val = await self.eval_expr_async(part)
                        self.env = saved_env
                        new_parts.append(Literal(val))
                return self.eval_expr(InterpString(parts=new_parts))

            # Chained comparisons with a direct await operand, e.g.
            # `1 < await f() < 3` - mirrors the sync implementation,
            # evaluating each operand once and short-circuiting
            # pairwise left to right.
            from .ast_nodes import ChainedComparison as _ChainedComparison2
            if isinstance(expr, _ChainedComparison2):
                left_val = await self.eval_expr_async(expr.operands[0])
                self.env = saved_env
                negate_list = getattr(expr, 'negate', None) or [False] * len(expr.ops)
                for i, op in enumerate(expr.ops):
                    right_val = await self.eval_expr_async(expr.operands[i + 1])
                    self.env = saved_env
                    pair_result = self.eval_expr(Binary(Literal(left_val), op, Literal(right_val)))
                    truth = self.truthy(pair_result)
                    if negate_list[i]:
                        truth = not truth
                    if not truth:
                        return False
                    left_val = right_val
                return True

            # Generator expression containing a direct await (e.g.
            # `list(await f(x) for x in xs)`) - iterate with the async
            # evaluator, collecting like the sync genexpr path does.
            if isinstance(expr, GeneratorExpression) and _node_contains_await(expr):
                gen_expr = cast(GeneratorExpression, expr)
                if gen_expr.is_async or any(clause.is_async for clause in gen_expr.extra_clauses):
                    raise RuntimeErrorEL("Async generator expressions not yet supported")
                values: List[Any] = []
                comp_env = Env(self.env, is_block_scope=True, is_comp_scope=True)

                async def run_agclauses(idx: int) -> None:
                    if idx == -1:
                        iterable_val = await self.eval_expr_async(gen_expr.iterable)
                        self.env = saved_env
                        if isinstance(iterable_val, (ELInstance, ELClass)):
                            iterable_val = self._to_iterable(iterable_val)
                        if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                            raise _iteration_type_error(iterable_val)
                        for v in cast(Iterable[Any], iterable_val):
                            loop_env = comp_env
                            self._define_comp_var(loop_env, gen_expr.var, v)
                            prev_env = self.env
                            try:
                                self.env = loop_env
                                if gen_expr.condition is not None and not self.truthy(await self.eval_expr_async(gen_expr.condition)):
                                    continue
                                if len(gen_expr.extra_clauses) > 0:
                                    await run_agclauses(0)
                                else:
                                    values.append(await self.eval_expr_async(gen_expr.expr))
                            finally:
                                self.env = prev_env
                    else:
                        clause = gen_expr.extra_clauses[idx]
                        iterable_val = await self.eval_expr_async(clause.iterable)
                        self.env = saved_env
                        if isinstance(iterable_val, (ELInstance, ELClass)):
                            iterable_val = self._to_iterable(iterable_val)
                        if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                            raise _iteration_type_error(iterable_val)
                        for v in cast(Iterable[Any], iterable_val):
                            loop_env = comp_env
                            self._define_comp_var(loop_env, clause.var, v)
                            prev_env = self.env
                            try:
                                self.env = loop_env
                                if clause.condition is not None and not self.truthy(await self.eval_expr_async(clause.condition)):
                                    continue
                                if idx + 1 < len(gen_expr.extra_clauses):
                                    await run_agclauses(idx + 1)
                                else:
                                    values.append(await self.eval_expr_async(gen_expr.expr))
                            finally:
                                self.env = prev_env

                await run_agclauses(-1)

                def _py_gen():
                    for val in values:
                        yield val

                class _AsyncGenExprGenerator:
                    def __init__(self):
                        self._python_gen = _py_gen()

                    def __iter__(self):
                        return self

                    def __next__(self):
                        return next(self._python_gen)

                return _AsyncGenExprGenerator()

            # For most expressions, use sync version.
            return self.eval_expr(expr)
        finally:
            # Always restore environment
            self.env = saved_env

    def exec_stmt(self, stmt: Stmt):
        """Execute a single statement.

        Dispatches to appropriate handlers based on statement type. This is the
        core statement execution method, handling:
        - Expressions (ExprStmt)
        - Assignments (Assign, DestructureAssign, AttrAssign, IndexAssign)
        - Control flow (If, While, For, Match, TryExcept, With)
        - Definitions (FuncDef, ClassDef)
        - Flow control (Return, Break, Continue, Raise)

        Args:
            stmt: The AST statement node to execute

        Raises:
            RuntimeErrorEL: If execution encounters an error (undefined variable,
                           type error, etc.)
            ReturnValue: To signal function return (caught by function call handler)
            BreakException: To signal loop break (caught by loop handler)
            ContinueException: To signal loop continue (caught by loop handler)
        """
        # Debugger: pause before executing each statement when enabled
        try:
            self._maybe_debug_pause()
        except AttributeError:
            # Older objects without debugger helpers
            pass
        if isinstance(stmt, Block):
            self.exec_block(stmt, self.env)
            return
        if isinstance(stmt, ExprStmt):
            self.eval_expr(stmt.expr)
            return
        if isinstance(stmt, ClassDef):
            # PEP 695 type parameters (`class Stack[T]:`): see the
            # matching FuncDef case above for why these are bound to
            # their own name rather than fully discarded.
            for _tp in getattr(stmt, 'type_params', None) or ():
                self.env.define(_tp, _tp)
            # Create class environment for methods/attrs
            def _resolve_base(dotted_name: str):
                if '.' not in dotted_name:
                    return self.env.get(dotted_name)
                parts = dotted_name.split('.')
                cur = self.env.get(parts[0])
                for part in parts[1:]:
                    if isinstance(cur, dict):
                        if part not in cur:
                            raise RuntimeErrorEL(f"Cannot resolve base class '{dotted_name}'")
                        cur = cur[part]
                    elif hasattr(cur, part):
                        cur = getattr(cur, part)
                    else:
                        raise RuntimeErrorEL(f"Cannot resolve base class '{dotted_name}'")
                return cur
            def _is_typing_generic_placeholder(bv) -> bool:
                # `class Box(Generic[T]):` / `class Foo(Protocol[T]):` -
                # the subscript is already discarded by the parser,
                # leaving just a reference to typing.Generic/Protocol/
                # etc., which EL represents as a plain _GenericAlias
                # instance (never an ELClass, since EL doesn't implement
                # real generics or structural typing). Since it
                # contributes no actual behavior, treat it as if it
                # weren't listed as a base at all, rather than erroring -
                # for any such typing placeholder, not just Generic.
                if isinstance(bv, ELInstance) and bv.cls.name == '_GenericAlias':
                    return True
                # `class Foo(object):` - a common, harmless explicit-base
                # idiom (every EL class already implicitly derives from
                # the same implicit object behavior at the end of its
                # MRO) - EL's global `object` is a plain dict of default
                # dunders (__setattr__/__new__/...), not an ELClass, so
                # it previously failed the "Base class must be a class"
                # check below instead of being treated as a no-op base.
                if isinstance(bv, dict) and bv is self.globals.values.get('object'):
                    return True
                return False
            base_cls = None
            extra_bases: List[ELClass] = []
            if stmt.bases is not None and len(stmt.bases) > 0:
                # Multiple inheritance path
                resolved_bases = []
                for base_var in stmt.bases:
                    bv = _resolve_base(base_var.name)
                    if _is_typing_generic_placeholder(bv):
                        continue
                    if not isinstance(bv, ELClass):
                        raise _type_error(f"Base class '{base_var.name}' must be a class")
                    if bv in resolved_bases:
                        raise _type_error(f"duplicate base class {bv.name}")
                    resolved_bases.append(bv)
                if resolved_bases:
                    base_cls = resolved_bases[0]
                    extra_bases = resolved_bases[1:]
            elif stmt.base is not None:
                base_val = _resolve_base(stmt.base.name)
                if _is_typing_generic_placeholder(base_val):
                    base_val = None
                if base_val is not None and not isinstance(base_val, ELClass):
                    # Known limitation: subclassing a native builtin type
                    # (list, dict, str, ...) isn't supported - those are
                    # plain Python types, never ELClass instances, so
                    # there's nothing to attach a derived ELClass to.
                    raise _type_error(
                        f"Base class must be a class (subclassing the builtin '{stmt.base.name}' is not supported)"
                    )
                base_cls = base_val
            # Temporary env to collect methods as Functions and attributes
            class_env = Env(self.env, is_class_scope=True)
            # Populated with the ELClass once it is built; functions defined
            # in this class body close over it for implicit `__class__`.
            class_cell = [_CLASS_CELL_UNSET]
            class_env._class_cell = class_cell
            prev_env = self.env
            self._class_body_annotated_names_stack.append([])
            try:
                self.env = class_env
                self.exec_block(stmt.body, class_env)
            finally:
                self.env = prev_env
                annotated_names = self._class_body_annotated_names_stack.pop()
            # Collect attributes (functions and literals) from class_env
            attrs: Dict[str, Any] = {}
            for k, v in class_env.values.items():
                attrs[k] = v
            if annotated_names:
                attrs['__annotations__'] = {name: ann for name, ann in annotated_names}
            attrs['__doc__'] = self._extract_docstring(stmt.body)
            # A class that defines __eq__ but not __hash__ in its own body
            # becomes unhashable (__hash__ implicitly set to None), exactly
            # like real Python - otherwise two equal instances could hash
            # differently and silently violate the hash/eq invariant in a
            # set/dict. Previously this was simply never enforced, so such
            # instances fell back to a default identity-based hash instead
            # of raising "unhashable type: 'X'".
            if '__eq__' in attrs and '__hash__' not in attrs:
                attrs['__hash__'] = None
            elcls = ELClass(stmt.name, base_cls, attrs, extra_bases)
            class_cell[0] = elcls

            # __set_name__ hook: any class-body value that is itself an
            # ELInstance defining __set_name__ (a descriptor, e.g.
            # Field() assigned to a class attribute) gets told its own
            # attribute name and owning class right after the class is
            # built, mirroring Python's descriptor protocol - previously
            # never dispatched at all, so a descriptor had no way to
            # learn which name it was bound to.
            # Iterate over a snapshot: a __set_name__ hook is allowed to set
            # attributes on the owning class (e.g. registering itself or
            # caching metadata on `owner`), which mutates `attrs` - CPython
            # calls the hook for the names present at class creation and
            # does not raise "dictionary changed size during iteration".
            for attr_name, attr_val in list(attrs.items()):
                if isinstance(attr_val, ELInstance):
                    r = self._try_dunder(attr_val, '__set_name__', [elcls, attr_name])
                    if r is not _MISSING:
                        pass

            # __init_subclass__ hook: called on the nearest ancestor that
            # defines it, with the new class as the implicit first arg
            # (mirroring Python's classmethod-implicit-cls convention),
            # whenever this class has any base at all.
            if base_cls is not None or extra_bases:
                class_kwargs_evaluated = {
                    k: self.eval_expr(v) for k, v in (getattr(stmt, 'class_kwargs', None) or {}).items()
                }
                for ancestor in _c3_mro(elcls)[1:]:
                    if '__init_subclass__' in ancestor.attrs:
                        hook = ancestor.attrs['__init_subclass__']
                        if isinstance(hook, Function):
                            bound_hook = Function(hook.name, hook.params, hook.body, hook.closure)
                            for attr_name in ("_default_exprs", "vararg", "kwvar", "kwonly_count", "__doc__"):
                                if hasattr(hook, attr_name):
                                    setattr(bound_hook, attr_name, getattr(hook, attr_name))
                            setattr(bound_hook, '_bound_class_only', elcls)
                            setattr(bound_hook, '_bound_class', ancestor)
                            if class_kwargs_evaluated:
                                kw_values = dict(class_kwargs_evaluated)
                                if getattr(bound_hook, 'kwvar', None):
                                    kwvar_items = {k: kw_values.pop(k) for k in list(kw_values.keys()) if k not in bound_hook.params}
                                    if kwvar_items:
                                        setattr(bound_hook, '_pending_kw_capture', kwvar_items)
                                setattr(bound_hook, '_pending_kw_values', kw_values)
                            bound_hook(self, [])
                        break

            # Apply decorators if any (bottom-to-top order)
            if stmt.decorators:
                for dec_expr in reversed(stmt.decorators):
                    decorator = self.eval_expr(dec_expr)
                    elcls = self._apply_decorator(decorator, elcls)

            self.env.assign(stmt.name, elcls)
            return
        if isinstance(stmt, Assign):
            # Support simple variable assignment and attribute assignment via name like 'obj.attr' packed into Assign when parser emits Assign only for Var; to enable attribute set, detect name with dot and resolve
            if '.' in stmt.name:
                # Split 'a.b' path
                parts = stmt.name.split('.')
                target = self.env.get(parts[0])
                for p in parts[1:-1]:
                    if isinstance(target, dict):
                        target = target[p]
                    elif isinstance(target, ELInstance):
                        target = target.get_attr(p)
                    elif isinstance(target, ELClass):
                        target = target.get_attr(p)
                    else:
                        raise _set_attr_type_error(target, p)
                final_attr = parts[-1]
                value = self.eval_expr(stmt.value)
                if isinstance(target, dict):
                    target[final_attr] = value
                elif isinstance(target, ELInstance):
                    target.set_attr(final_attr, value)
                elif isinstance(target, ELClass):
                    target.set_attr(final_attr, value)
                elif isinstance(target, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction, BuiltinFunction)):
                    # Functions are objects too (like in Python): allow
                    # arbitrary attributes, e.g. functools.wraps setting
                    # __name__/__doc__ on a wrapper function.
                    setattr(target, final_attr, value)
                else:
                    raise _set_attr_type_error(target, final_attr)
            else:
                val = self.eval_expr(stmt.value)
                self.env.assign(stmt.name, val)
            return
        if isinstance(stmt, DestructureAssign):
            val = self.eval_expr(stmt.value)
            if not isinstance(val, (list, tuple)):
                # Like Python, destructuring accepts any iterable, not
                # just list/tuple - a dict (iterates its keys), a
                # string, a set, or an ELInstance defining __iter__.
                if val is None or not hasattr(val, '__iter__'):
                    raise _type_error(f"cannot unpack non-iterable {_display_type_name(val)} object")
                val = list(self._to_iterable(val))
            if len(val) != len(stmt.names):
                if len(val) > len(stmt.names):
                    raise _value_error(f"too many values to unpack (expected {len(stmt.names)}, got {len(val)})")
                raise _value_error(f"not enough values to unpack (expected {len(stmt.names)}, got {len(val)})")
            for name, item in zip(stmt.names, val):
                self.env.assign(name, item)
            return
        if isinstance(stmt, DestructureAssignNested):
            val = self.eval_expr(stmt.value)
            if isinstance(val, ELInstance):
                val = list(self._to_iterable(val))
            # Allow strings as iterables (they unpack to characters)
            elif not isinstance(val, (list, tuple, str)):
                raise _type_error(f"cannot unpack non-iterable {_display_type_name(val)} object")
            # Convert string to list of characters for unpacking
            if isinstance(val, str):
                val = list(val)
            self._bind_pattern(stmt.pattern, val)
            return
        from .ast_nodes import AttrAssign as _AttrAssign, IndexAssign as _IndexAssign
        if isinstance(stmt, _AttrAssign):
            target = self.eval_expr(stmt.obj)
            value = self.eval_expr(stmt.value)
            self._assign_attr(target, stmt.attr, value)
            return
        if isinstance(stmt, _IndexAssign):
            target = self.eval_expr(stmt.sequence)
            if isinstance(stmt.index, SliceExpr):
                start = self.eval_expr(stmt.index.start) if stmt.index.start is not None else None
                end = self.eval_expr(stmt.index.end) if stmt.index.end is not None else None
                step = self.eval_expr(stmt.index.step) if stmt.index.step is not None else None
                index = slice(start, end, step)
            else:
                index = self.eval_expr(stmt.index)
            value = self.eval_expr(stmt.value)
            self._assign_index(target, index, value)
            return
        if isinstance(stmt, If):
            if self.truthy(self.eval_expr(stmt.cond)):
                self.exec_block(stmt.then_branch, self.env)
            else:
                executed = False
                for cond, block in stmt.elifs:
                    if self.truthy(self.eval_expr(cond)):
                        self.exec_block(block, self.env)
                        executed = True
                        break
                if not executed and stmt.else_branch:
                    self.exec_block(stmt.else_branch, self.env)
            return
        if isinstance(stmt, While):
            broke = False
            while self.truthy(self.eval_expr(stmt.cond)):
                try:
                    self.exec_block(stmt.body, self.env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    broke = True
                    break
            if not broke and stmt.else_body is not None:
                self.exec_block(stmt.else_body, self.env)
            return
        if isinstance(stmt, For):
            # Handle async for loops
            if stmt.is_async:
                # Async for requires event loop
                async def _async_for_impl():
                    aiter_obj = self.eval_expr(stmt.iterable)

                    # Check if object has __aiter__ method
                    async_iter = _resolve_aiter(self, aiter_obj)
                    if async_iter is None:
                        raise _async_iteration_type_error(aiter_obj)

                    # Iterate using __anext__
                    while True:
                        try:
                            if hasattr(async_iter, '__anext__'):
                                val = await cast(Any, async_iter).__anext__()
                            else:
                                raise RuntimeErrorEL(
                                    f"Async iterator does not have __anext__ method",
                                    getattr(stmt, 'line', None)
                                )

                            loop_env = Env(self.env, is_block_scope=True)
                            # Handle tuple unpacking in loop variable
                            if isinstance(stmt.var, str):
                                loop_env.assign(stmt.var, val)
                            else:
                                # Pattern unpacking (tuple with potential star patterns)
                                # Temporarily set environment for _bind_pattern
                                prev_env = self.env
                                self.env = loop_env
                                try:
                                    self._bind_pattern(stmt.var, val)
                                finally:
                                    self.env = prev_env
                            try:
                                await self.exec_block_async(stmt.body, loop_env)
                            except ContinueSignal:
                                continue
                            except BreakSignal:
                                break
                        except StopAsyncIteration:
                            break

                # Run the async for loop
                import asyncio
                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)

                loop.run_until_complete(_async_for_impl())
                return

            # Regular synchronous for loop
            it = self.eval_expr(stmt.iterable)
            if isinstance(it, ELClass):
                try:
                    class_iter = it.get_attr('__iter__')
                except RuntimeErrorEL:
                    class_iter = None
                if class_iter is None:
                    raise _type_error(f"'{it.name}' object is not iterable")
                it = class_iter(self, [])
            if isinstance(it, ELInstance):
                make_iter = getattr(self.env, '_el_make_iterable', None)
                if make_iter is None:
                    # Search up to global env for the factory registered by builtins
                    e = self.env
                    while e is not None:
                        if hasattr(e, '_el_make_iterable'):
                            make_iter = e._el_make_iterable
                            break
                        e = getattr(e, 'parent', None)
                if make_iter is None:
                    raise RuntimeErrorEL("Object is not iterable in for-loop", getattr(stmt, 'line', None))
                it = make_iter(it, self)
            elif it is None or not hasattr(it, "__iter__"):
                raise _type_error(f"'{_display_type_name(it)}' object is not iterable")
            iterable = cast(Iterable[Any], it)
            broke = False
            for val in iterable:
                loop_env = Env(self.env, is_block_scope=True)  # Mark as block scope
                # Bind the loop target like a normal assignment (into the
                # enclosing real scope, not this transient block scope) so
                # it survives the loop and closures late-bind like Python.
                if isinstance(stmt.var, str):
                    loop_env.assign(stmt.var, val)
                else:
                    # Pattern unpacking (tuple with potential star patterns)
                    # Temporarily set environment for _bind_pattern
                    prev_env = self.env
                    self.env = loop_env
                    try:
                        self._bind_pattern(stmt.var, val)
                    finally:
                        self.env = prev_env
                try:
                    self.exec_block(stmt.body, loop_env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    broke = True
                    break
            if not broke and stmt.else_body is not None:
                self.exec_block(stmt.else_body, self.env)
            return
        if isinstance(stmt, FuncDef):
            # PEP 695 type parameters (`def first[T](...)`): bind each
            # name to itself in the enclosing scope, the same no-op
            # stand-in `typing.TypeVar(name)` already returns, so default
            # values/annotations that reference it (`x: T`, `-> T`)
            # evaluate instead of raising Undefined variable. EL doesn't
            # model PEP 695's own annotation scoping - this just leaks
            # the binding into the defining scope, matching how EL
            # already discards/no-ops other generics machinery.
            for _tp in getattr(stmt, 'type_params', None) or ():
                self.env.define(_tp, _tp)
            # Create AsyncFunction for async def, regular Function for def
            if stmt.is_async:
                # Check if async function contains yield -> make it an async generator function
                if self._contains_yield(stmt.body):
                    fn = AsyncGeneratorFunction()
                    fn.name = stmt.name
                    fn.params = stmt.params
                    fn.body = stmt.body
                    fn.closure = self.env
                else:
                    fn = AsyncFunction(stmt.name, stmt.params, stmt.body, self.env)
            else:
                # Check if regular function contains yield -> make it a generator function
                if self._contains_yield(stmt.body):
                    fn = GeneratorFunction()
                    fn.name = stmt.name
                    fn.params = stmt.params
                    fn.body = stmt.body
                    fn.closure = self.env
                else:
                    fn = Function(stmt.name, stmt.params, stmt.body, self.env)
            default_exprs = getattr(stmt, "_default_exprs", None)
            if default_exprs:
                # Evaluated once, now, in the closure scope (matching
                # Python: default values are computed when the def
                # statement itself runs, not per-call) - previously
                # the raw expression ASTs were stored as-is and
                # re-evaluated lazily against whatever environment
                # happened to be active at *call* time instead.
                setattr(fn, "_default_exprs", {k: self.eval_expr(v) for k, v in default_exprs.items()})
            if getattr(stmt, 'vararg', None):
                setattr(fn, 'vararg', stmt.vararg)
            if getattr(stmt, 'kwvar', None):
                setattr(fn, 'kwvar', stmt.kwvar)
            # Store positional-only parameter count
            posonly_count = getattr(stmt, 'posonly_count', 0)
            if posonly_count > 0:
                setattr(fn, 'posonly_count', posonly_count)
            # Store keyword-only parameter count (params after a bare '*')
            kwonly_count = getattr(stmt, 'kwonly_count', 0)
            if kwonly_count > 0:
                setattr(fn, 'kwonly_count', kwonly_count)
            # Type annotations are evaluated eagerly (like Python's default,
            # non-`from __future__ import annotations` behavior) and
            # exposed via __annotations__, but never enforced at call time.
            annotation_exprs = getattr(stmt, '_annotation_exprs', None)
            def _unwrap_annotation(v):
                ev = self.eval_expr(v)
                return getattr(ev, '_python_type', ev)
            setattr(fn, '__annotations__', {k: _unwrap_annotation(v) for k, v in annotation_exprs.items()} if annotation_exprs else {})
            setattr(fn, '__doc__', self._extract_docstring(stmt.body))

            # Apply decorators if any (bottom-to-top order)
            if stmt.decorators:
                for dec_expr in reversed(stmt.decorators):
                    decorator = self.eval_expr(dec_expr)
                    fn = self._apply_decorator(decorator, fn)

            # Like a plain assignment in Python, a function definition binds
            # its name in the enclosing real scope - not in the transient
            # block-scope Env a `for` loop body runs in, which would make the
            # function vanish after the loop (and fail to overwrite an
            # existing outer binding of the same name).
            self.env.assign(stmt.name, fn)
            return
        if isinstance(stmt, Return):
            value = self.eval_expr(stmt.value) if stmt.value is not None else None
            raise ReturnSignal(value)
        if isinstance(stmt, Break):
            raise BreakSignal()
        if isinstance(stmt, Continue):
            raise ContinueSignal()
        if isinstance(stmt, PassStmt):
            return
        if isinstance(stmt, AnnAssign):
            if self._class_body_annotated_names_stack:
                try:
                    ann_val = self.eval_expr(stmt.annotation)
                except RuntimeErrorEL:
                    ann_val = None
                self._class_body_annotated_names_stack[-1].append((stmt.name, ann_val))
            if stmt.value is not None:
                self.env.assign(stmt.name, self.eval_expr(stmt.value))
            return
        if isinstance(stmt, AssertStmt):
            cond = self.eval_expr(stmt.expr)
            if not self.truthy(cond):
                # A bare `assert cond` (no message) raises AssertionError
                # with no args at all in real Python - str(e) == "", not
                # some placeholder message like "Assertion failed".
                msg = self.eval_expr(stmt.message) if stmt.message is not None else ""
                exc = RuntimeErrorEL(str(msg), getattr(stmt, 'line', None))
                exc.el_pytype = AssertionError
                exc._original_message = str(msg)
                raise exc
            return
        if isinstance(stmt, GlobalStmt):
            for name in stmt.names:
                self.env._global_names.add(name)
            return
        if isinstance(stmt, NonlocalStmt):
            for name in stmt.names:
                self.env._nonlocal_names.add(name)
            return
        if isinstance(stmt, DelStmt):
            from .ast_nodes import Index as _Index, Binary as _BinDel, Var as _Var, Literal as _Lit
            target = stmt.target
            if isinstance(target, (TupleLiteral, ListLiteral)):
                # `del (a, b)` / `del [a, b]` - delete each target in order,
                # matching CPython's parenthesized/bracketed del targets.
                for sub_target in target.elements:
                    self.exec_stmt(DelStmt(sub_target, getattr(stmt, 'line', 0)))
                return
            if isinstance(target, _Var):
                self.env.delete(target.name)
            elif isinstance(target, _Index):
                obj = self.eval_expr(target.sequence)
                idx = self.eval_expr(target.index)
                if isinstance(obj, ELInstance):
                    r = self._try_dunder(obj, '__delitem__', [idx])
                    if r is not _MISSING:
                        return
                    raise _type_error(f"'{obj.cls.name}' object doesn't support item deletion")
                if isinstance(idx, ELInstance) and isinstance(obj, (list, tuple, str, bytes, bytearray, memoryview)):
                    # __index__ coercion is a *sequence*-indexing protocol -
                    # it must NOT apply to dict/set-like targets, where the
                    # ELInstance is the lookup key itself (hashed/compared
                    # via __hash__/__eq__, not converted to an int). See the
                    # matching guard in the Index-read path above.
                    r = self._try_dunder(idx, '__index__', [])
                    if r is not _MISSING:
                        idx = _check_index_result(r)
                try:
                    del obj[idx]
                except KeyError as e:
                    # Re-raise with the *original* key, not str(e) - str()
                    # on a KeyError already reprs its arg (str(KeyError(5))
                    # == "5"), so wrapping that string as the new
                    # KeyError's arg double-repr'd it (KeyError(5) became
                    # KeyError('5')) instead of preserving the original
                    # type/value.
                    raise KeyError(e.args[0] if e.args else str(e)) from e
                except IndexError as e:
                    raise IndexError(str(e)) from e
            elif isinstance(target, _BinDel) and target.op == 'attr':
                obj = self.eval_expr(target.left)
                attr = target.right.value if isinstance(target.right, _Lit) else str(self.eval_expr(target.right))
                self._del_attr(obj, attr)
            elif isinstance(target, SliceExpr):
                obj = self.eval_expr(target.sequence)
                start = self.eval_expr(target.start) if target.start is not None else None
                end = self.eval_expr(target.end) if target.end is not None else None
                step = self.eval_expr(target.step) if target.step is not None else None
                idx = slice(start, end, step)
                if isinstance(obj, ELInstance):
                    r = self._try_dunder(obj, '__delitem__', [idx])
                    if r is not _MISSING:
                        return
                    raise _type_error(f"'{obj.cls.name}' object doesn't support item deletion")
                idx = slice(self._slice_bound(idx.start), self._slice_bound(idx.stop), self._slice_bound(idx.step))
                del obj[idx]
            else:
                raise RuntimeErrorEL("del: invalid target")
            return
        if isinstance(stmt, RaiseStmt):
            if stmt.expr is None:
                # A bare `raise` inside an `except SomeType as e:` handler
                # for a raw Python exception (not an EL UserExceptionEL
                # value) must re-raise that actual exception object, not
                # wrap self.current_exception (which is never set along
                # that path) into a bogus UserExceptionEL(None).
                raw = getattr(self, '_current_raw_exception', None)
                if raw is not None:
                    raise raw
                if self.current_exception is None:
                    # A bare `raise` with no active exception is a
                    # RuntimeError in Python (catchable as such), not an
                    # uncatchable UserExceptionEL(None) ("Error: None").
                    raise _runtime_error("No active exception to reraise")
                # re-raise currently stored one
                raise UserExceptionEL(self.current_exception)
            value = self.eval_expr(stmt.expr)
            # `raise e` where e was bound by `except X as e:` yields the
            # _ExceptionValue wrapper (not a dict), which previously fell
            # through to the generic BaseException(value) wrap below - so
            # the re-raised exception lost its type and `except ValueError:`
            # stopped matching it (CPython re-raises the same exception
            # object). Unwrap back to the underlying exception dict first.
            if isinstance(value, _ExceptionValue):
                value = value._exc_dict
            # Normalize: if already exception instance dict keep; if ExceptionClass produce instance
            if isinstance(value, ELExceptionGroup):
                pass  # raise as-is; TryExcept handler will recognize it
            elif isinstance(value, ExceptionClass):
                value = value()
            elif isinstance(value, type) and issubclass(value, BaseException):
                # `raise NotImplementedError` (a bare Python exception
                # class, not called) - equivalent to `raise
                # NotImplementedError()`, matching Python's own rule that
                # raise accepts either an exception instance or class.
                value = value()
            elif isinstance(value, BaseException):
                # `raise KeyError("z")` (a real Python exception instance,
                # e.g. from calling a builtin like KeyError/ValueError) -
                # keep it as itself so the existing Python-exception
                # matching (isinstance(py_exc, cls)) in TryExcept catches
                # it, instead of wrapping it into an EL BaseException dict
                # which only ExceptionClass-style matching would see. This
                # must also happen when a `from` cause is present: the old
                # `and stmt.cause is None` guard sent `raise TypeError(...)
                # from e` into the generic BaseException(value) wrap below,
                # so its __type__ became BaseException and `except
                # TypeError:` stopped matching it entirely.
                pass
            elif not (isinstance(value, dict) and '__type__' in value):
                # wrap generic value
                base = self.globals.get('BaseException')
                value = base(value)
            # Implicit exception chaining (PEP 3134): raising a new
            # exception while another one is being handled (i.e. inside an
            # `except`/`finally` block) records that active exception as
            # __context__ on the new one - unless it is the same object
            # (a bare/identity re-raise), which keeps its old context.
            active_ctx = self.current_exception
            if active_ctx is None:
                active_ctx = getattr(self, '_current_raw_exception', None)
            active_ctx = _el_visible_exception(active_ctx)
            if active_ctx is not None and active_ctx is not value:
                if isinstance(value, dict) and '__type__' in value:
                    if isinstance(active_ctx, dict) and '__type__' in active_ctx:
                        value['__context__'] = _ExceptionValue(active_ctx)
                    else:
                        value['__context__'] = active_ctx
                elif isinstance(value, BaseException):
                    if isinstance(active_ctx, BaseException):
                        value.__context__ = active_ctx
                    else:
                        value.__context__ = _py_exception_for_cause(active_ctx)
            # Handle 'raise X from Y'
            if stmt.cause is not None:
                cause_val = self.eval_expr(stmt.cause)
                # `raise X from e` where e was bound by `except Y as e:`
                # yields the _ExceptionValue wrapper, not the underlying
                # dict - unwrap it the same way `value` is unwrapped above,
                # so type(exc.__cause__) reports the real exception type
                # instead of the generic _ExceptionValue/Exception.
                if isinstance(cause_val, _ExceptionValue):
                    cause_val = cause_val._exc_dict
                if isinstance(cause_val, ExceptionClass):
                    cause_val = cause_val()
                if isinstance(value, BaseException):
                    if cause_val is None:
                        value.__suppress_context__ = True
                    else:
                        value.__cause__ = _py_exception_for_cause(cause_val)
                elif cause_val is None:
                    value['__suppress_context__'] = True
                else:
                    value['__cause__'] = cause_val
                    # CPython sets __suppress_context__ = True whenever
                    # __cause__ is set (the cause replaces the implicit
                    # context in tracebacks).
                    value['__suppress_context__'] = True
            if isinstance(value, BaseException) and not isinstance(value, ELExceptionGroup):
                raise value
            raise UserExceptionEL(value)
        if isinstance(stmt, TryExcept):
            # Preserve any enclosing except handler's active exception
            # across this statement - an inner try/except completing must
            # not clear the outer handler's exception and break a following
            # bare `raise`.
            prev_current_exception = self.current_exception
            prev_raw_exception = getattr(self, '_current_raw_exception', None)
            # Handle except* (exception group) blocks
            if stmt.except_star_handlers:
                pending_exc = None
                try:
                    self.exec_block(stmt.try_block, self.env)
                except UserExceptionEL as ue:
                    exc_obj = ue.value
                    # Flatten to ELExceptionGroup
                    if isinstance(exc_obj, ELExceptionGroup):
                        group = exc_obj
                    else:
                        group = ELExceptionGroup('', [exc_obj])
                    unhandled = list(group.exceptions)
                    for type_name, var_name, block in stmt.except_star_handlers:
                        # Find matching exceptions (recursing into nested
                        # exception groups like CPython's group split)
                        try:
                            cls = self.env.get(type_name) if type_name else None
                        except RuntimeErrorEL:
                            cls = None
                        def _match_ex(ex):
                            if cls is None:
                                return True
                            if isinstance(cls, type) and issubclass(cls, BaseException):
                                return isinstance(ex, cls)
                            if isinstance(cls, ExceptionClass):
                                return (isinstance(ex, dict) and
                                        isinstance(ex.get('__type__'), ExceptionClass) and
                                        ex['__type__'].name == cls.name)
                            if isinstance(cls, ELClass):
                                return _exc_matches_elclass(ex, cls)
                            return False
                        matched, remaining = _split_except_star_children(unhandled, _match_ex)
                        if matched:
                            sub_group = ELExceptionGroup(group.message, matched)
                            if var_name:
                                self.env.assign(var_name, sub_group)
                            prev_handler_current = self.current_exception
                            prev_handler_raw = getattr(self, '_current_raw_exception', None)
                            self.current_exception = sub_group
                            self._current_raw_exception = None
                            try:
                                self.exec_block(block, self.env)
                            except BaseException as handler_exc:
                                if not isinstance(handler_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                                    self._attach_implicit_context(handler_exc, self.current_exception)
                                    pending_exc = handler_exc
                                raise
                            finally:
                                self._unbind_except_target(self.env, var_name)
                                self.current_exception = prev_handler_current
                                self._current_raw_exception = prev_handler_raw
                            unhandled = remaining
                    if unhandled:
                        remaining_group = ELExceptionGroup(group.message, unhandled)
                        pending_exc = UserExceptionEL(remaining_group)
                        raise pending_exc
                except BaseException as py_exc:
                    # A raw Python BaseExceptionGroup/ExceptionGroup (e.g.
                    # from a real asyncio.TaskGroup's __aexit__, raised
                    # directly as a Python exception rather than via EL's
                    # own `raise`/UserExceptionEL) bypassed the
                    # UserExceptionEL branch above entirely, so except*
                    # never got a chance to match against its sub-
                    # exceptions at all. Flatten the same way, falling
                    # back to treating a lone non-group exception as a
                    # single-exception group (matching Python's own
                    # behavior for `except*` against a plain exception).
                    # Must be BaseException, not Exception, so a bare
                    # `except* BaseException:`/`except* KeyboardInterrupt:`
                    # can still match a raw KeyboardInterrupt/SystemExit.
                    if isinstance(py_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                        raise
                    if isinstance(py_exc, BaseExceptionGroup):
                        raw_unhandled = list(py_exc.exceptions)
                        group_message = py_exc.message
                    else:
                        raw_unhandled = [py_exc]
                        group_message = ''
                    # Unwrap each sub-exception's UserExceptionEL wrapper
                    # (if any) to the EL-level value it carries - see the
                    # matching comment in the async except* path above.
                    unhandled = [ue.value if isinstance(ue, UserExceptionEL) else ue for ue in raw_unhandled]
                    for type_name, var_name, block in stmt.except_star_handlers:
                        if not type_name:
                            cls = None
                            match_all = True
                        else:
                            match_all = False
                            try:
                                cls = self.env.get(type_name)
                            except RuntimeErrorEL:
                                cls = None
                        def _match_ex(ex):
                            if match_all:
                                return True
                            ex_type = _exc_type_of(ex)
                            if isinstance(cls, type) and issubclass(cls, BaseException):
                                if isinstance(ex, cls):
                                    return True
                                if isinstance(ex_type, type) and issubclass(ex_type, cls):
                                    return True
                                tagged = getattr(ex, 'el_pytype', None)
                                if tagged is not None and isinstance(tagged, type) and issubclass(tagged, cls):
                                    return True
                                return False
                            if isinstance(cls, ExceptionClass):
                                if isinstance(ex_type, ExceptionClass) and ex_type.name == cls.name:
                                    return True
                                py_builtin = __builtins__.get(cls.name) if isinstance(__builtins__, dict) else getattr(__builtins__, cls.name, None)
                                if isinstance(py_builtin, type) and issubclass(py_builtin, BaseException) and isinstance(ex, py_builtin):
                                    return True
                                return False
                            if isinstance(cls, ELClass):
                                return _exc_matches_elclass(ex, cls)
                            return False
                        matched, remaining = _split_except_star_children(unhandled, _match_ex)
                        if matched:
                            sub_group = ELExceptionGroup(group_message, matched)
                            if var_name:
                                self.env.assign(var_name, sub_group)
                            prev_handler_current = self.current_exception
                            prev_handler_raw = getattr(self, '_current_raw_exception', None)
                            self.current_exception = sub_group
                            self._current_raw_exception = None
                            try:
                                self.exec_block(block, self.env)
                            except BaseException as handler_exc:
                                if not isinstance(handler_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                                    self._attach_implicit_context(handler_exc, self.current_exception)
                                    pending_exc = handler_exc
                                raise
                            finally:
                                self._unbind_except_target(self.env, var_name)
                                self.current_exception = prev_handler_current
                                self._current_raw_exception = prev_handler_raw
                            unhandled = remaining
                    if unhandled:
                        if len(unhandled) == len(raw_unhandled):
                            pending_exc = py_exc
                            raise py_exc
                        remaining_group = ELExceptionGroup(group_message, unhandled)
                        pending_exc = UserExceptionEL(remaining_group)
                        raise pending_exc
                except BaseException as base_exc:
                    if not isinstance(base_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                        pending_exc = base_exc
                    raise
                finally:
                    if pending_exc is not None:
                        if isinstance(pending_exc, UserExceptionEL):
                            self.current_exception = pending_exc.value
                            self._current_raw_exception = None
                        else:
                            self.current_exception = None
                            self._current_raw_exception = pending_exc
                    else:
                        self.current_exception = prev_current_exception
                        self._current_raw_exception = prev_raw_exception
                    try:
                        if stmt.finally_block:
                            try:
                                self.exec_block(stmt.finally_block, self.env)
                            except BaseException as fin_exc:
                                active_fin = self.current_exception
                                if active_fin is None:
                                    active_fin = getattr(self, '_current_raw_exception', None)
                                self._attach_implicit_context(fin_exc, active_fin)
                                raise
                    finally:
                        self.current_exception = prev_current_exception
                        self._current_raw_exception = prev_raw_exception
                return
            pending_exc = None
            try:
                self.exec_block(stmt.try_block, self.env)
            except UserExceptionEL as ue:
                handled = False
                exc_obj = ue.value
                prev_active = prev_current_exception
                if prev_active is None:
                    prev_active = prev_raw_exception
                self._attach_implicit_context(exc_obj, prev_active)
                self.current_exception = exc_obj
                self._current_raw_exception = None
                for type_name, var_name, block in stmt.handlers:
                    match = False
                    if type_name is None:
                        match = True
                    else:
                        try:
                            # Handle dotted exception type names (e.g., asyncio.TimeoutError)
                            if '.' in type_name:
                                parts = type_name.split('.')
                                cls = self.env.get(parts[0])
                                for part in parts[1:]:
                                    if isinstance(cls, dict):
                                        cls = cls.get(part)
                                    elif hasattr(cls, part):
                                        cls = getattr(cls, part)
                                    else:
                                        raise RuntimeErrorEL(f"Cannot resolve {type_name}")
                            else:
                                cls = self.env.get(type_name)

                            # Check if it's an EL exception class
                            if isinstance(cls, ExceptionClass):
                                if cls.is_instance(exc_obj):
                                    match = True
                            # Check if it's a Python exception class
                            elif isinstance(cls, type) and issubclass(cls, BaseException):
                                # Check if the caught exception is a Python exception of this type
                                if isinstance(exc_obj, cls):
                                    match = True
                            elif isinstance(cls, ELClass):
                                # User-defined EL class in `except MyError:` -
                                # match only instances of that class (or a
                                # subclass), not act as a catch-all.
                                if _exc_matches_elclass(exc_obj, cls):
                                    match = True
                            else:
                                # treat it as variable name (legacy syntax 'except e:')
                                if var_name is None:
                                    var_name = type_name
                                match = True
                                type_name = None
                        except RuntimeErrorEL:
                            # name not found -> treat as variable binding catch-all
                            if var_name is None:
                                var_name = type_name
                            match = True
                            type_name = None
                    if match:
                        # Use current environment - don't create separate scope
                        if var_name:
                            # For EL exceptions (dicts), wrap with _ExceptionValue
                            # to expose .args, .__cause__, .__context__, etc. while
                            # maintaining backward compatibility for str()/bool()/eq.
                            # Python exceptions are used as-is.
                            if isinstance(exc_obj, dict) and '__type__' in exc_obj:
                                self.env.assign(var_name, _ExceptionValue(exc_obj))
                            elif isinstance(exc_obj, dict) and 'value' in exc_obj:
                                self.env.assign(var_name, exc_obj.get('value'))
                            else:
                                self.env.assign(var_name, exc_obj)
                        try:
                            self.exec_block(block, self.env)
                        except BaseException as handler_exc:
                            if not isinstance(handler_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                                self._attach_implicit_context(handler_exc, self.current_exception)
                                pending_exc = handler_exc
                            raise
                        finally:
                            self._unbind_except_target(self.env, var_name)
                        handled = True
                        break
                if not handled:
                    # rethrow
                    pending_exc = ue
                    raise
            except BaseException as py_exc:
                # Handle Python exceptions (e.g., from asyncio, FFI calls, etc.)
                # and EL engine-level faults (RuntimeErrorEL, e.g. 1/0 or a bad
                # int()/float() conversion). A bare `except:`/`except e:` or an
                # unrecognized type name catches these; control-flow signals
                # never are. This must be BaseException, not Exception: a raw
                # KeyboardInterrupt/SystemExit/GeneratorExit raised from EL
                # code (`raise KeyboardInterrupt()`) is itself a BaseException,
                # not an Exception, and real Python's bare `except:` still
                # catches it (only a typed `except Exception:` wouldn't) -
                # the matching loop below already only matches a typed
                # handler against `isinstance(py_exc, cls)`, so narrowing to
                # Exception here only made the bare/catch-all case miss too.
                if isinstance(py_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                    raise

                prev_active = prev_current_exception
                if prev_active is None:
                    prev_active = prev_raw_exception
                self._attach_implicit_context(py_exc, prev_active)
                handled = False
                for type_name, var_name, block in stmt.handlers:
                    match = False
                    if type_name is None:
                        # Catch-all handler
                        match = True
                    else:
                        try:
                            # Handle dotted exception type names
                            if '.' in type_name:
                                parts = type_name.split('.')
                                cls = self.env.get(parts[0])
                                for part in parts[1:]:
                                    if isinstance(cls, dict):
                                        cls = cls.get(part)
                                    elif hasattr(cls, part):
                                        cls = getattr(cls, part)
                                    else:
                                        raise RuntimeErrorEL(f"Cannot resolve {type_name}")
                            else:
                                cls = self.env.get(type_name)

                            # Check if it's a Python exception class
                            if isinstance(cls, type) and issubclass(cls, BaseException):
                                if isinstance(py_exc, cls):
                                    match = True
                                else:
                                    # Engine-raised errors (RuntimeErrorEL) can be
                                    # tagged with the Python exception type they
                                    # represent (e.g. a keyword-only-argument
                                    # violation tagged as TypeError), since
                                    # RuntimeErrorEL itself only subclasses
                                    # Exception and can't be a real instance of
                                    # every builtin exception type it stands in for.
                                    tagged = getattr(py_exc, 'el_pytype', None)
                                    if tagged is not None and isinstance(tagged, type) and issubclass(tagged, cls):
                                        match = True
                            elif isinstance(cls, ExceptionClass):
                                # EL placeholder classes like StopIteration/ValueError
                                # shadow real Python builtin exception types of the
                                # same name (e.g. a raw StopIteration raised by a
                                # generator). Match by name against the real
                                # exception's MRO so those still get caught.
                                py_builtin = __builtins__.get(cls.name) if isinstance(__builtins__, dict) else getattr(__builtins__, cls.name, None)
                                if isinstance(py_builtin, type) and issubclass(py_builtin, BaseException):
                                    if isinstance(py_exc, py_builtin):
                                        match = True
                                    else:
                                        tagged = getattr(py_exc, 'el_pytype', None)
                                        if tagged is not None and isinstance(tagged, type) and issubclass(tagged, py_builtin):
                                            match = True
                            elif isinstance(cls, ELClass):
                                if _exc_matches_elclass(py_exc, cls):
                                    match = True
                            else:
                                # Unknown type, treat as catch-all
                                if var_name is None:
                                    var_name = type_name
                                match = True
                                type_name = None
                        except RuntimeErrorEL:
                            # name not found -> treat as variable binding catch-all
                            if var_name is None:
                                var_name = type_name
                            match = True
                            type_name = None

                    if match:
                        # Use current environment - don't create separate scope
                        if var_name:
                            # RuntimeErrorEL's message is what EL code should
                            # see (matches how UserExceptionEL already binds
                            # its plain message/value, not the exception
                            # wrapper object).
                            if isinstance(py_exc, RuntimeErrorEL):
                                self.env.assign(var_name, _el_pytype_binding_value(py_exc))
                            else:
                                self.env.assign(var_name, py_exc)
                        prev_raw_exc = getattr(self, '_current_raw_exception', None)
                        prev_curr_exc = self.current_exception
                        self.current_exception = None
                        self._current_raw_exception = py_exc
                        try:
                            self.exec_block(block, self.env)
                        except BaseException as handler_exc:
                            if not isinstance(handler_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                                self._attach_implicit_context(handler_exc, self._current_raw_exception)
                                pending_exc = handler_exc
                            raise
                        finally:
                            self._unbind_except_target(self.env, var_name)
                            self._current_raw_exception = prev_raw_exc
                            self.current_exception = prev_curr_exc
                        handled = True
                        break

                if not handled:
                    # Re-raise Python exception
                    pending_exc = py_exc
                    raise
            except BaseException as base_exc:
                if not isinstance(base_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                    pending_exc = base_exc
                raise
            else:
                if stmt.else_block:
                    try:
                        self.exec_block(stmt.else_block, self.env)
                    except BaseException as else_exc:
                        if not isinstance(else_exc, (ReturnSignal, BreakSignal, ContinueSignal)):
                            pending_exc = else_exc
                        raise
            finally:
                if pending_exc is not None:
                    if isinstance(pending_exc, UserExceptionEL):
                        self.current_exception = pending_exc.value
                        self._current_raw_exception = None
                    else:
                        self.current_exception = None
                        self._current_raw_exception = pending_exc
                else:
                    self.current_exception = prev_current_exception
                    self._current_raw_exception = prev_raw_exception
                try:
                    if stmt.finally_block:
                        try:
                            self.exec_block(stmt.finally_block, self.env)
                        except BaseException as fin_exc:
                            active_fin = self.current_exception
                            if active_fin is None:
                                active_fin = getattr(self, '_current_raw_exception', None)
                            self._attach_implicit_context(fin_exc, active_fin)
                            raise
                finally:
                    self.current_exception = prev_current_exception
                    self._current_raw_exception = prev_raw_exception
            return
        if isinstance(stmt, ImportStmt):
            full_name = stmt.name
            module_obj = self.load_module(full_name)
            alias = getattr(stmt, 'alias', None)
            if alias:
                # Alias binds to the requested (possibly dotted) module object
                self.env.assign(alias, module_obj)
            else:
                # Without alias, bind the top-level package name for dotted imports
                top = full_name.split('.')[0]
                # Ensure top-level is loaded (load_module on full_name already ensures parents)
                self.env.assign(top, self.module_cache[top])
            return
        if isinstance(stmt, FromImportStmt):
            import os
            import difflib as _difflib
            # Resolve relative imports if present
            target_module = stmt.module
            rel = getattr(stmt, 'relative_level', 0)
            if rel:
                # Determine current module's package context
                cur_name = None
                # Find a module dict whose __file__ matches current_file_name
                for name, mod in self.module_cache.items():
                    if isinstance(mod, dict) and mod.get('__file__') == self.current_file_name:
                        cur_name = name
                        break
                if cur_name is None:
                    # If executing top-level (no module), relative import is invalid
                    raise RuntimeErrorEL("Relative import outside of module (no current module). Add an __init__.el and run inside a package module.")
                parts = cur_name.split('.')
                # A package's own __init__.el *is* that package (its
                # __package__ equals its own __name__ in real Python,
                # unlike a plain submodule whose __package__ is its
                # parent) - so a single-dot relative import from inside
                # it resolves within the same package, one level of
                # stripping less than a plain submodule needs. Without
                # this, `from .sub import x` inside mypkg/__init__.el
                # resolved to the top-level module 'sub' instead of
                # 'mypkg.sub', since parts[:len(parts)-rel] stripped
                # 'mypkg' itself off for rel=1.
                effective_rel = rel - 1 if os.path.basename(self.current_file_name or '') == '__init__.el' else rel
                if len(parts) < effective_rel:
                    raise RuntimeErrorEL(f"Relative import goes beyond top-level package (module '{cur_name}', level={rel})")
                base = parts[:len(parts) - effective_rel] if effective_rel else parts
                if target_module:
                    target_module = '.'.join(base + target_module.split('.'))
                else:
                    target_module = '.'.join(base)
            module_name_resolved = target_module
            if module_name_resolved == '__future__':
                # Real Python's __future__ module just holds markers
                # (e.g. `annotations`) consumed by the compiler itself,
                # not a real importable module with a filesystem
                # presence - EL doesn't implement any of the behavior
                # changes these flags request (annotations are never
                # stringified either way), but the statement itself
                # must be a harmless no-op rather than a "module not
                # found" crash, since real code commonly has
                # `from __future__ import annotations` as the very
                # first line for forward-compatibility.
                return
            module_obj = self.load_module(module_name_resolved)
            # star import
            if len(stmt.names) == 1 and stmt.names[0][0] == '*':
                # Real Python's `from module import *` only imports the
                # names listed in module.__all__ when it's defined,
                # instead of every public (non-underscore) name - this
                # was previously ignored for EL-authored modules (whose
                # module_obj is a plain dict), unlike the FFI-module
                # import-star path (see get __all__ comment above),
                # which silently over-imported every public name.
                all_list = module_obj.get('__all__') if isinstance(module_obj, dict) else None
                if all_list is not None:
                    for k in all_list:
                        if k in module_obj:
                            self.env.assign(k, module_obj[k])
                else:
                    for k, v in module_obj.items():
                        if not k.startswith('_') and k != '__name__':
                            self.env.assign(k, v)
                # If star-import from a package, also bring immediate submodules
                pkg_dir = module_obj.get('__path__') if isinstance(module_obj, dict) else None
                if isinstance(pkg_dir, str):
                    try:
                        for entry in os.listdir(pkg_dir):
                            if entry.startswith('_'):
                                continue
                            full = os.path.join(pkg_dir, entry)
                            name = None
                            if os.path.isfile(full) and entry.endswith('.el'):
                                name = entry[:-3]
                            elif os.path.isdir(full) and os.path.isfile(os.path.join(full, '__init__.el')):
                                name = entry
                            if name:
                                sub = self.load_module(f"{stmt.module}.{name}")
                                self.env.assign(name, sub)
                    except Exception:
                        pass
                return
            for orig, alias in stmt.names:
                if orig in module_obj:
                    self.env.assign(alias, module_obj[orig])
                    continue
                # If not present as attribute, try importing as submodule: from pkg import mod
                sub_name = f"{module_name_resolved}.{orig}"
                try:
                    sub_mod = self.load_module(sub_name)
                    self.env.assign(alias, sub_mod)
                except RuntimeErrorEL:
                    # Suggest close matches from module exports and immediate submodules
                    keys = [k for k in module_obj.keys() if not k.startswith('_')]
                    pkg_dir = module_obj.get('__path__') if isinstance(module_obj, dict) else None
                    if isinstance(pkg_dir, str):
                        try:
                            for entry in os.listdir(pkg_dir):
                                if entry.startswith('_'):
                                    continue
                                full = os.path.join(pkg_dir, entry)
                                name = None
                                if os.path.isfile(full) and entry.endswith('.el'):
                                    name = entry[:-3]
                                elif os.path.isdir(full) and os.path.isfile(os.path.join(full, '__init__.el')):
                                    name = entry
                                if name and name not in keys:
                                    keys.append(name)
                        except Exception:
                            pass
                    hint = ""
                    if keys:
                        m = _difflib.get_close_matches(orig, keys, n=1, cutoff=0.78)
                        if m:
                            hint = f" (did you mean '{m[0]}'?)"
                    raise RuntimeErrorEL(f"Symbol '{orig}' not found in module '{module_name_resolved}'{hint}")
            return
        if isinstance(stmt, With):
            # Handle async with context managers
            if stmt.is_async:
                async def _async_with_impl():
                    mgr = self.eval_expr(stmt.expr)

                    # Resolve __aenter__ and __aexit__ from the manager
                    def _get_attr(obj, name: str):
                        if isinstance(obj, ELInstance):
                            return obj.get_attr(name, _type_only=True)
                        if isinstance(obj, ELClass):
                            return obj.get_attr(name)
                        if isinstance(obj, dict):
                            if name in obj:
                                return obj[name]
                        # Also check Python objects (for FFI)
                        if hasattr(obj, name):
                            return getattr(obj, name)
                        raise _async_context_manager_type_error(obj)

                    try:
                        aenter_fn = _get_attr(mgr, '__aenter__')
                        aexit_fn = _get_attr(mgr, '__aexit__')
                    except RuntimeErrorEL:
                        raise

                    # Call __aenter__ (should return a coroutine)
                    if isinstance(aenter_fn, AsyncFunction):
                        enter_coro = aenter_fn(self, [])
                        enter_val = await enter_coro
                    elif callable(aenter_fn):
                        enter_coro = cast(Any, aenter_fn)()
                        enter_val = await cast(Any, enter_coro)
                    else:
                        raise _not_callable_type_error(aenter_fn)

                    # Bind the variable in current environment
                    if stmt.var is not None:
                        if isinstance(stmt.var, str):
                            self.env.assign(stmt.var, enter_val)
                        else:
                            self._bind_pattern(stmt.var, enter_val)

                    try:
                        await self.exec_block_async(stmt.body, self.env)
                    except UserExceptionEL as ue:
                        # On EL exception, pass the exception value to __aexit__
                        exc_type = _exc_type_of(ue.value)
                        if isinstance(aexit_fn, AsyncFunction):
                            exit_coro = aexit_fn(self, [exc_type, ue.value, None])
                            res = await exit_coro
                        elif callable(aexit_fn):
                            exit_coro = cast(Any, aexit_fn)(exc_type, ue.value, None)
                            res = await cast(Any, exit_coro)
                        else:
                            raise _not_callable_type_error(aexit_fn)

                        if self.truthy(res):
                            return
                        raise
                    except (ReturnSignal, BreakSignal, ContinueSignal):
                        # Ensure __aexit__(None, None, None) is called
                        if isinstance(aexit_fn, AsyncFunction):
                            await aexit_fn(self, [None, None, None])
                        elif callable(aexit_fn):
                            await cast(Any, aexit_fn)(None, None, None)
                        else:
                            raise _not_callable_type_error(aexit_fn)
                        raise
                    except BaseException as py_exc:
                        # Raw Python exceptions (e.g. int("x"), a real
                        # asyncio.CancelledError from a timeout, or a
                        # KeyboardInterrupt/SystemExit raised from EL code)
                        # are not UserExceptionEL, so without this branch
                        # __aexit__ was never called at all. Must be
                        # BaseException, not Exception: CancelledError and
                        # KeyboardInterrupt/SystemExit/GeneratorExit are
                        # BaseException, not Exception, and real Python's
                        # __aexit__ still runs for them (control-flow
                        # signals are excluded above, not here).
                        exc_info = [type(py_exc), py_exc, None]
                        if isinstance(aexit_fn, AsyncFunction):
                            res = await aexit_fn(self, exc_info)
                        elif callable(aexit_fn):
                            res = await cast(Any, aexit_fn)(*exc_info)
                        else:
                            raise _not_callable_type_error(aexit_fn)

                        if self.truthy(res):
                            return
                        raise
                    else:
                        # Normal path
                        if isinstance(aexit_fn, AsyncFunction):
                            await aexit_fn(self, [None, None, None])
                        elif callable(aexit_fn):
                            await cast(Any, aexit_fn)(None, None, None)
                        else:
                            raise _not_callable_type_error(aexit_fn)

                # Run the async with block
                import asyncio
                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)

                loop.run_until_complete(_async_with_impl())
                return

            # Regular synchronous with statement
            mgr = self.eval_expr(stmt.expr)
            # Resolve __enter__ and __exit__ from the manager
            def _get_attr(obj, name: str):
                if isinstance(obj, ELInstance):
                    return obj.get_attr(name, _type_only=True)
                if isinstance(obj, ELClass):
                    return obj.get_attr(name)
                if isinstance(obj, dict):
                    if name in obj:
                        return obj[name]
                from .ffi import PythonObject as _WithPyObj
                if isinstance(obj, _WithPyObj):
                    return obj.get_attr(name)
                if hasattr(obj, name):
                    return getattr(obj, name)
                raise _context_manager_type_error(obj)

            def _needs_three_arg_exit(raw_py_callable):
                # A genuine external Python object's __exit__ - e.g.
                # tempfile.TemporaryDirectory()/tarfile.open() - expects
                # Python's own (exc_type, exc_value, traceback) 3-arg
                # convention. EL's own Python-implemented classes (e.g.
                # ELFile) follow EL's single-exception-value convention
                # instead, so distinguish by how many parameters __exit__
                # actually declares rather than assuming every raw
                # callable wants 3.
                try:
                    import inspect as _inspect
                    return len(_inspect.signature(raw_py_callable).parameters) >= 3
                except (TypeError, ValueError):
                    return True

            def _call_cm_fn(fn, args, is_exit=False):
                from .ffi import PythonMethod as _WithPyMethod, PythonFunction as _WithPyFunc
                if isinstance(fn, _WithPyFunc):
                    # A PythonFunction-wrapped callable (e.g. a callable
                    # Python object like sqlite3.Connection used as
                    # `with con:`) takes EL's (interp, args) convention,
                    # not `fn(*args)` - previously hit the generic
                    # `callable(fn)` branch below and raised
                    # "PythonFunction.__call__() missing 2 required
                    # positional arguments: 'interp' and 'args'".
                    if is_exit and _needs_three_arg_exit(fn.py_func):
                        exc_value = args[0] if args else None
                        exc_type = _exc_type_of(exc_value) if exc_value is not None else None
                        return fn(self, [exc_type, exc_value, None])
                    return fn(self, args)
                if isinstance(fn, _WithPyMethod):
                    if is_exit and _needs_three_arg_exit(fn.py_method):
                        exc_value = args[0] if args else None
                        exc_type = _exc_type_of(exc_value) if exc_value is not None else None
                        return fn(self, [exc_type, exc_value, None])
                    return fn(self, args)
                if isinstance(fn, (Function, BuiltinFunction)):
                    # An EL class's own __exit__ may declare Python's
                    # usual 3-param (exc_type, exc, tb) signature
                    # instead of EL's single-exception-value shortcut -
                    # expand to match, the same way the raw-callable and
                    # PythonMethod branches below already do (previously
                    # this branch always passed `args` through
                    # unchanged, raising "Missing required argument"
                    # for any EL __exit__ declaring 3 params).
                    if is_exit and isinstance(fn, Function) and (len(fn.params) >= 3 or getattr(fn, 'vararg', None)):
                        exc_value = args[0] if args else None
                        exc_type = _exc_type_of(exc_value) if exc_value is not None else None
                        return fn(self, [exc_type, exc_value, None])
                    return fn(self, args)
                if callable(fn):
                    if is_exit and _needs_three_arg_exit(fn):
                        exc_value = args[0] if args else None
                        exc_type = _exc_type_of(exc_value) if exc_value is not None else None
                        return fn(exc_type, exc_value, None)
                    return fn(*args)
                raise _not_callable_type_error(fn)

            try:
                enter_fn = _get_attr(mgr, '__enter__')
                exit_fn = _get_attr(mgr, '__exit__')
            except RuntimeErrorEL:
                raise _context_manager_type_error(mgr)
            # Call __enter__
            enter_val = _call_cm_fn(enter_fn, [])
            # Bind the variable in current environment - a plain name,
            # or a (possibly nested) tuple-unpacking pattern for
            # `with CM() as (a, b):`.
            if stmt.var is not None:
                if isinstance(stmt.var, str):
                    self.env.assign(stmt.var, enter_val)
                else:
                    self._bind_pattern(stmt.var, enter_val)
            try:
                self.exec_block(stmt.body, self.env)
            except UserExceptionEL as ue:
                res = _call_cm_fn(exit_fn, [ue.value], is_exit=True)
                if self.truthy(res):
                    return
                raise
            except ReturnSignal:
                _call_cm_fn(exit_fn, [None], is_exit=True)
                raise
            except BreakSignal:
                _call_cm_fn(exit_fn, [None], is_exit=True)
                raise
            except ContinueSignal:
                _call_cm_fn(exit_fn, [None], is_exit=True)
                raise
            except BaseException as py_exc:
                # Raw Python exceptions (e.g. `raise KeyError(...)`, FFI
                # errors) bypass UserExceptionEL entirely, so __exit__
                # must still be given a chance to see/suppress them. Must
                # be BaseException, not Exception: a raw KeyboardInterrupt/
                # SystemExit/GeneratorExit raised from EL code is itself a
                # BaseException, and real Python's __exit__ still runs for
                # one of those (only the control-flow signals above are
                # genuinely not exceptions at all).
                res = _call_cm_fn(exit_fn, [py_exc], is_exit=True)
                if self.truthy(res):
                    return
                raise
            else:
                _call_cm_fn(exit_fn, [None], is_exit=True)
            return
        if isinstance(stmt, Match):
            value = self.eval_expr(stmt.expr)
            # Try each case
            for case in stmt.cases:
                # Match patterns against value, staging captures so a
                # partially-matched pattern leaves the environment untouched;
                # commit them with normal scope assignment once it succeeds
                # (before evaluating the guard, matching Python, where a
                # guard failure still leaves the pattern's bindings in place).
                bindings = {}
                if self._match_pattern(case.pattern, value, self.env, bindings):
                    for _name, _val in bindings.items():
                        self.env.assign(_name, _val)
                    if case.guard is not None:
                        if not self.truthy(self.eval_expr(case.guard)):
                            continue
                    # Execute body in current environment
                    self.exec_block(case.body, self.env)
                    break
            return
        raise RuntimeErrorEL(f"Unknown statement {stmt}")

    def _unbind_except_target(self, env, name):
        """Delete the `except ... as name:` binding when its clause exits.

        CPython deletes the exception variable at the end of the handler
        clause (an implicit `del name`, run even when the body returned,
        raised, or already deleted it). Resolve through Env.delete so
        global/nonlocal declarations and block scopes behave like a real
        `del name` statement; a binding the body already deleted is ignored
        (CPython's cleanup doesn't raise either).
        """
        if not name:
            return
        try:
            env.delete(name)
        except RuntimeErrorEL:
            pass

    def _attach_implicit_context(self, exc, active):
        """Set `exc`'s implicit __context__ to `active` (PEP 3134),
        mirroring CPython's automatic chaining for exceptions raised while
        another exception is being handled (or propagating through a
        finally block).

        Used at the points where an exception raised implicitly - e.g. by a
        builtin call such as `int("bad")` or `1 / 0` inside an `except`
        block, rather than by an explicit `raise` statement (those are
        annotated in RaiseStmt itself) - surfaces to the interpreter:
        when a TryExcept catches it while an enclosing handler is active,
        or when it escapes a handler/finally block body.

        Like CPython, an existing __context__ is overwritten: the engine's
        own _augment_error() re-wrap sets a Python-level __context__ to
        the inner RuntimeErrorEL when an error gets its traceback text
        attached, which is interpreter-implementation noise, not an EL
        exception the user would ever see."""
        if isinstance(exc, UserExceptionEL):
            exc = exc.value
        active = _el_visible_exception(active)
        if active is None or exc is active:
            return
        if isinstance(exc, dict) and '__type__' in exc:
            if isinstance(active, dict) and '__type__' in active:
                exc['__context__'] = _ExceptionValue(active)
            else:
                exc['__context__'] = active
        elif isinstance(exc, BaseException):
            if isinstance(active, BaseException):
                exc.__context__ = active
            else:
                try:
                    exc.__context__ = _py_exception_for_cause(active)
                except Exception:
                    pass

    def _match_el_exception_handler(self, exc_obj, handlers):
        """Find the first handler (type_name, var_name, block) matching a
        UserExceptionEL's value, mirroring TryExcept's own matching
        rules. Returns (var_name_to_bind_or_None, bind_value, block) on
        a match, or None if nothing matched. Shared between the sync and
        async TryExcept implementations so both get identical,
        correct type matching (previously the async path treated every
        handler as an unconditional catch-all)."""
        for type_name, var_name, block in handlers:
            match = False
            if type_name is None:
                match = True
            else:
                try:
                    if '.' in type_name:
                        parts = type_name.split('.')
                        cls = self.env.get(parts[0])
                        for part in parts[1:]:
                            if isinstance(cls, dict):
                                cls = cls.get(part)
                            elif hasattr(cls, part):
                                cls = getattr(cls, part)
                            else:
                                raise RuntimeErrorEL(f"Cannot resolve {type_name}")
                    else:
                        cls = self.env.get(type_name)

                    if isinstance(cls, ExceptionClass):
                        if cls.is_instance(exc_obj):
                            match = True
                    elif isinstance(cls, type) and issubclass(cls, BaseException):
                        if isinstance(exc_obj, cls):
                            match = True
                    elif isinstance(cls, ELClass):
                        if _exc_matches_elclass(exc_obj, cls):
                            match = True
                    else:
                        if var_name is None:
                            var_name = type_name
                        match = True
                except RuntimeErrorEL:
                    if var_name is None:
                        var_name = type_name
                    match = True
            if match:
                if isinstance(exc_obj, dict) and '__type__' in exc_obj:
                    bind_value = _ExceptionValue(exc_obj)
                elif isinstance(exc_obj, dict) and 'value' in exc_obj:
                    bind_value = exc_obj.get('value')
                else:
                    bind_value = exc_obj
                return (var_name, bind_value, block)
        return None

    def _match_py_exception_handler(self, py_exc, handlers):
        """Same as _match_el_exception_handler, but for a raw Python
        exception (FFI errors, engine faults like RuntimeErrorEL, etc.)."""
        for type_name, var_name, block in handlers:
            match = False
            if type_name is None:
                match = True
            else:
                try:
                    if '.' in type_name:
                        parts = type_name.split('.')
                        cls = self.env.get(parts[0])
                        for part in parts[1:]:
                            if isinstance(cls, dict):
                                cls = cls.get(part)
                            elif hasattr(cls, part):
                                cls = getattr(cls, part)
                            else:
                                raise RuntimeErrorEL(f"Cannot resolve {type_name}")
                    else:
                        cls = self.env.get(type_name)

                    if isinstance(cls, type) and issubclass(cls, BaseException):
                        if isinstance(py_exc, cls):
                            match = True
                        else:
                            tagged = getattr(py_exc, 'el_pytype', None)
                            if tagged is not None and isinstance(tagged, type) and issubclass(tagged, cls):
                                match = True
                    elif isinstance(cls, ExceptionClass):
                        py_builtin = __builtins__.get(cls.name) if isinstance(__builtins__, dict) else getattr(__builtins__, cls.name, None)
                        if isinstance(py_builtin, type) and issubclass(py_builtin, BaseException):
                            if isinstance(py_exc, py_builtin):
                                match = True
                            else:
                                tagged = getattr(py_exc, 'el_pytype', None)
                                if tagged is not None and isinstance(tagged, type) and issubclass(tagged, py_builtin):
                                    match = True
                    elif isinstance(cls, ELClass):
                        if _exc_matches_elclass(py_exc, cls):
                            match = True
                    else:
                        if var_name is None:
                            var_name = type_name
                        match = True
                except RuntimeErrorEL:
                    if var_name is None:
                        var_name = type_name
                    match = True
            if match:
                if isinstance(py_exc, RuntimeErrorEL):
                    bind_value = _el_pytype_binding_value(py_exc)
                else:
                    bind_value = py_exc
                return (var_name, bind_value, block)
        return None

    def _try_builtin_aug_assign(self, op, left, right):
        """In-place semantics for augmented assignment on builtin mutable
        containers: Python's list.__iadd__/__imul__, set in-place ops, and
        dict.__ior__ mutate the left operand and return it (preserving
        object identity), unlike the plain binary operators which build a
        new object. Also covers list += accepting any iterable (tuple,
        generator/ELInstance, etc.), not just another list. Returns
        _MISSING when this doesn't apply, so the caller falls back to the
        plain binary operator."""
        if isinstance(left, list):
            if op == '+':
                if isinstance(right, ELInstance):
                    right = self._to_iterable(right)
                if right is None or not hasattr(right, '__iter__'):
                    return _MISSING
                left.extend(right)
                return left
            if op == '*':
                if isinstance(right, ELInstance):
                    idx = self._try_dunder(right, '__index__', [])
                    if idx is _MISSING:
                        return _MISSING
                    right = _check_index_result(idx)
                if not isinstance(right, int):
                    return _MISSING
                if right <= 0:
                    del left[:]
                else:
                    left[:] = left * int(right)
                return left
            return _MISSING
        if isinstance(left, set):
            if op == '|' and isinstance(right, (set, frozenset)):
                left.update(right)
                return left
            if op == '|' and isinstance(right, ELInstance):
                right = self._to_iterable(right)
                if right is not None and hasattr(right, '__iter__'):
                    left.update(right)
                    return left
                return _MISSING
            if op == '&' and isinstance(right, (set, frozenset)):
                left.intersection_update(right)
                return left
            if op == '&' and isinstance(right, ELInstance):
                right = self._to_iterable(right)
                if right is not None and hasattr(right, '__iter__'):
                    left.intersection_update(right)
                    return left
                return _MISSING
            if op == '-' and isinstance(right, (set, frozenset)):
                left.difference_update(right)
                return left
            if op == '-' and isinstance(right, ELInstance):
                right = self._to_iterable(right)
                if right is not None and hasattr(right, '__iter__'):
                    left.difference_update(right)
                    return left
                return _MISSING
            if op == '^' and isinstance(right, (set, frozenset)):
                left.symmetric_difference_update(right)
                return left
            if op == '^' and isinstance(right, ELInstance):
                right = self._to_iterable(right)
                if right is not None and hasattr(right, '__iter__'):
                    left.symmetric_difference_update(right)
                    return left
                return _MISSING
            return _MISSING
        if isinstance(left, dict):
            if op == '|' and isinstance(right, dict):
                left.update(right)
                return left
            if op == '|' and isinstance(right, ELInstance):
                right = self._to_iterable(right)
                if right is not None and hasattr(right, '__iter__'):
                    left.update(right)
                    return left
                return _MISSING
            return _MISSING
        if isinstance(left, bytearray):
            if op == '+':
                if isinstance(right, (bytes, bytearray)):
                    left.extend(right)
                    return left
                if isinstance(right, ELInstance):
                    right = self._to_iterable(right)
                if right is None or not hasattr(right, '__iter__'):
                    return _MISSING
                left.extend(right)
                return left
            if op == '*':
                if isinstance(right, ELInstance):
                    idx = self._try_dunder(right, '__index__', [])
                    if idx is _MISSING:
                        return _MISSING
                    right = _check_index_result(idx)
                if not isinstance(right, int):
                    return _MISSING
                if right <= 0:
                    del left[:]
                else:
                    left[:] = left * int(right)
                return left
            return _MISSING
        return _MISSING

    def eval_expr(self, expr: Expr):
        """Evaluate an expression and return its value.

        The core expression evaluator, handling all expression types:
        - Literals (int, str, bool, None, lists, dicts, sets)
        - Variables (Var)
        - Operators (Binary, Unary, Comparison)
        - Function calls (Call)
        - Comprehensions (List, Dict, Set)
        - Lambda functions
        - Attribute access (dot notation)
        - Subscript access (indexing)
        - Walrus operator (AssignExpr)
        - Conditional expressions (ternary)
        - Await expressions
        - Yield expressions

        This method is called ~7,490 times for the benchmark workload and
        accounts for ~45% of total runtime. Performance-critical.

        Args:
            expr: The AST expression node to evaluate

        Returns:
            The evaluated value (can be any Python/EL type)

        Raises:
            RuntimeErrorEL: If evaluation encounters an error (undefined variable,
                           type error, invalid operation, etc.)
        """
        # Fast-path optimization: Use __class__.__name__ for most common cases
        # This avoids isinstance() overhead for Literal and Var (most frequent)
        expr_type = expr.__class__.__name__

        # Fast path for Literal (most common - constants like numbers, strings)
        if expr_type == 'Literal':
            return expr.value  # type: ignore[attr-defined]

        # Fast path for Var (second most common - variable lookups)
        # Inline Env.get() to avoid function call overhead
        if expr_type == 'Var':
            var_name = expr.name  # type: ignore[attr-defined]
            env = self.env
            visible_class = env._visible_class_scope()
            crossed_function = False
            while env is not None:
                # Mirror Env.get(): honor static global/nonlocal declarations
                # and UnboundLocalError/NameError for a statically-local name
                # read before it has been assigned.
                if env.is_class_scope and env is not visible_class:
                    crossed_function = True
                    env = env.parent
                    continue
                if var_name in env._global_names:
                    root = env
                    while root.parent is not None:
                        root = root.parent
                    if var_name in root.values:
                        return root.values[var_name]
                    raise _name_error(f"Undefined variable '{var_name}'")
                if var_name in env._nonlocal_names:
                    p = env.parent
                    while p is not None:
                        if not p.is_class_scope and var_name in p.values:
                            return p.values[var_name]
                        p = p.parent
                    raise _name_error(f"Undefined variable '{var_name}'")
                if var_name in env.values:
                    return env.values[var_name]
                if var_name in env._local_names:
                    if crossed_function:
                        raise _name_error(
                            f"cannot access free variable '{var_name}' where it is not associated with a value in enclosing scope"
                        )
                    raise _unbound_local_error(
                        f"cannot access local variable '{var_name}' where it is not associated with a value"
                    )
                if not env.is_block_scope:
                    crossed_function = True
                env = env.parent
            raise _name_error(f"Undefined variable '{var_name}'")

        # Fast path for Binary (third most common - arithmetic and comparisons)
        # Inline common operators to avoid isinstance() overhead
        if expr_type == 'Binary':
            op = expr.op  # type: ignore[attr-defined]

            # Fast-path for arithmetic operators (most common)
            if op in ('+', '-', '*', '/', '//', '%', '**'):
                left = self.eval_expr(expr.left)  # type: ignore[attr-defined]
                right = self.eval_expr(expr.right)  # type: ignore[attr-defined]

                aug_op = getattr(expr, 'aug_op', None)
                if aug_op and not isinstance(left, ELInstance):
                    inplace = self._try_builtin_aug_assign(op, left, right)
                    if inplace is not _MISSING:
                        return inplace

                if isinstance(left, ELInstance) or isinstance(right, ELInstance):
                    aug_op = getattr(expr, 'aug_op', None)
                    if aug_op and isinstance(left, ELInstance):
                        r = self._try_dunder(left, aug_op, [right])
                        # An in-place dunder returning NotImplemented is
                        # not the result: Python falls back to the regular
                        # binary dunder (and its reflected counterpart).
                        if r is not _MISSING and r is not NotImplemented:
                            return r
                    _OP_DUNDER = {'+': '__add__', '-': '__sub__', '*': '__mul__',
                                  '/': '__truediv__', '//': '__floordiv__',
                                  '%': '__mod__', '**': '__pow__'}
                    _OP_RDUNDER = {'__add__': '__radd__', '__sub__': '__rsub__',
                        '__mul__': '__rmul__', '__truediv__': '__rtruediv__',
                        '__floordiv__': '__rfloordiv__', '__mod__': '__rmod__',
                        '__pow__': '__rpow__'}
                    rdunder = _OP_RDUNDER[_OP_DUNDER[op]]
                    tried_reflected = False
                    # CPython's subclass rule: a proper-subclass right
                    # operand that overrides the reflected dunder gets
                    # priority over left's non-reflected method.
                    if self._right_has_reflected_priority(left, right, rdunder, require_different=True):
                        tried_reflected = True
                        r = self._try_dunder(right, rdunder, [left])
                        if r is not _MISSING and r is not NotImplemented:
                            return r
                    r = self._try_dunder(left, _OP_DUNDER[op], [right])
                    if r is not _MISSING and r is not NotImplemented:
                        return r
                    if not tried_reflected:
                        r = self._try_dunder(right, rdunder, [left])
                        if r is not _MISSING and r is not NotImplemented:
                            return r
                    if isinstance(left, ELInstance) and isinstance(right, ELInstance):
                        raise _type_error(
                            f"unsupported operand type(s) for {op}: '{left.cls.name}' and '{right.cls.name}'"
                        )
                    if op == '*':
                        # Sequence repetition ("x" * n / [1,2] * n) goes
                        # through __index__, not __mul__/__rmul__, in
                        # real Python - a custom int-like ELInstance
                        # (defining only __index__, no __mul__) with no
                        # dunder match above would otherwise fall through
                        # to a raw Python `seq * ELInstance`, which
                        # raises "can't multiply sequence by non-int".
                        if isinstance(right, ELInstance) and isinstance(left, (str, list, tuple, bytes, bytearray)):
                            idx = self._try_dunder(right, '__index__', [])
                            if idx is not _MISSING:
                                return left * _check_index_result(idx)
                        if isinstance(left, ELInstance) and isinstance(right, (str, list, tuple, bytes, bytearray)):
                            idx = self._try_dunder(left, '__index__', [])
                            if idx is not _MISSING:
                                return right * _check_index_result(idx)
                try:
                    if op == '+': return left + right
                    if op == '-': return left - right
                    if op == '*': return left * right
                    if op == '/': return left / right
                    if op == '//': return left // right
                    if op == '%': return left % right
                    if op == '**': return left ** right
                except TypeError:
                    # Re-raise with the EL instance's own class name (e.g.
                    # 'Celsius') rather than Python's raw "unsupported
                    # operand type(s) for +: 'ELInstance' and 'str'" -
                    # only one side has no matching dunder here (both-
                    # ELInstance already raised its own message above).
                    if isinstance(left, ELInstance) or isinstance(right, ELInstance):
                        raise _type_error(
                            f"unsupported operand type(s) for {op}: '{_display_type_name(left)}' and '{_display_type_name(right)}'"
                        )
                    raise

            if op == '@':
                left = self.eval_expr(expr.left)  # type: ignore[attr-defined]
                right = self.eval_expr(expr.right)  # type: ignore[attr-defined]
                aug_op = getattr(expr, 'aug_op', None)
                if aug_op and isinstance(left, ELInstance):
                    r = self._try_dunder(left, aug_op, [right])
                    if r is not _MISSING and r is not NotImplemented:
                        return r
                tried_reflected = False
                if self._right_has_reflected_priority(left, right, '__rmatmul__', require_different=True):
                    tried_reflected = True
                    r = self._try_dunder(right, '__rmatmul__', [left])
                    if r is not _MISSING and r is not NotImplemented:
                        return r
                if isinstance(left, ELInstance):
                    r = self._try_dunder(left, '__matmul__', [right])
                    if r is not _MISSING and r is not NotImplemented:
                        return r
                if isinstance(right, ELInstance) and not tried_reflected:
                    r = self._try_dunder(right, '__rmatmul__', [left])
                    if r is not _MISSING and r is not NotImplemented:
                        return r
                raise _type_error(f"unsupported operand type(s) for @: '{_display_type_name(left)}' and '{_display_type_name(right)}'")

            # Fast-path for comparison operators
            if op in ('==', '!=', '<', '>', '<=', '>='):
                left = self.eval_expr(expr.left)  # type: ignore[attr-defined]
                right = self.eval_expr(expr.right)  # type: ignore[attr-defined]

                if isinstance(left, ELInstance) or isinstance(right, ELInstance):
                    _CMP_DUNDER = {'==': '__eq__', '!=': '__ne__', '<': '__lt__',
                                   '>': '__gt__', '<=': '__le__', '>=': '__ge__'}
                    _REFLECTED = {'==': '__eq__', '!=': '__ne__', '<': '__gt__',
                                  '>': '__lt__', '<=': '__ge__', '>=': '__le__'}
                    dname = _CMP_DUNDER[op]
                    tried_reflected = False
                    # CPython rich-comparison subclass rule: when the
                    # right operand's type is a proper subclass of the
                    # left operand's type, the right operand's reflected
                    # comparison has priority (even when inherited), e.g.
                    # E() < F() with F(E) calls F.__gt__ first.
                    if self._right_has_reflected_priority(left, right, _REFLECTED[op]):
                        tried_reflected = True
                        r_rev = self._try_dunder(right, _REFLECTED[op], [left])
                        if r_rev is not _MISSING and r_rev is not NotImplemented:
                            return r_rev
                    r = self._try_dunder(left, dname, [right])
                    if r is not _MISSING and r is not NotImplemented:
                        return r
                    # Also try the reflected dunder on `right` when `left`
                    # has no dunder at all (r is _MISSING, e.g. `left` is a
                    # plain int/str, not just an ELInstance returning
                    # NotImplemented) - matching Python's own reflected-
                    # comparison fallback, e.g. `10 < box` where
                    # int.__lt__(10, box) can't even be attempted, so
                    # Python tries box.__gt__(10) instead.
                    if (r is NotImplemented or r is _MISSING) and isinstance(right, ELInstance) and not tried_reflected:
                        r_rev = self._try_dunder(right, _REFLECTED[op], [left])
                        if r_rev is not _MISSING and r_rev is not NotImplemented:
                            return r_rev
                    if op == '==' and r is NotImplemented:
                        return left is right
                    if op == '!=' and r is NotImplemented:
                        return left is not right
                    # __ne__ fallback: not __eq__
                    if op == '!=' and isinstance(left, ELInstance):
                        r2 = self._try_dunder(left, '__eq__', [right])
                        if r2 is not _MISSING and r2 is not NotImplemented:
                            return not r2
                    # Derive >/<=/>= from __lt__ (and __eq__ where needed) when
                    # the class only defines __lt__, like Python's
                    # functools.total_ordering convention.
                    if op == '>' and isinstance(right, ELInstance):
                        r2 = self._try_dunder(right, '__lt__', [left])
                        # A NotImplemented sentinel from __lt__ must not be
                        # returned as the result of `>` - let it fall
                        # through to the normal unsupported-comparison path
                        # instead of leaking NotImplemented to the caller.
                        if r2 is not _MISSING and r2 is not NotImplemented:
                            return r2
                    if op in ('<=', '>=') and isinstance(left, ELInstance):
                        lt_args = (left, right) if op == '<=' else (right, left)
                        r2 = self._try_dunder(lt_args[0], '__lt__', [lt_args[1]])
                        if r2 is not _MISSING and r2 is not NotImplemented:
                            if r2:
                                return True
                            r3 = self._try_dunder(left, '__eq__', [right])
                            if r3 is not _MISSING and r3 is not NotImplemented:
                                return bool(r3)
                            if r3 is NotImplemented:
                                return left is right
                            return False
                try:
                    if op == '==': return left == right
                    if op == '!=': return left != right
                    if op == '<': return left < right
                    if op == '>': return left > right
                    if op == '<=': return left <= right
                    if op == '>=': return left >= right
                except TypeError:
                    if isinstance(left, ELInstance) or isinstance(right, ELInstance):
                        raise _type_error(
                            f"'{op}' not supported between instances of '{_display_type_name(left)}' and '{_display_type_name(right)}'"
                        )
                    raise

            # Fast-path for logical operators
            if op == 'and':
                left = self.eval_expr(expr.left)  # type: ignore[attr-defined]
                if not self.truthy(left):
                    return left
                return self.eval_expr(expr.right)  # type: ignore[attr-defined]

            if op == 'or':
                left = self.eval_expr(expr.left)  # type: ignore[attr-defined]
                if self.truthy(left):
                    return left
                return self.eval_expr(expr.right)  # type: ignore[attr-defined]

            # Fall through to isinstance() chain for special operators (attr, in, is, etc.)

        # Import AST nodes at the top to avoid UnboundLocalError
        from .ast_nodes import Yield, YieldFrom, ListComprehension, DictComprehension, SetComprehension, AssignExpr, ConditionalExpr, Lambda

        if isinstance(expr, Literal):
            return expr.value
        if isinstance(expr, Var):
            return self.env.get(expr.name)
        if isinstance(expr, Unary):
            r = self.eval_expr(expr.right)
            if expr.op == "-":
                if isinstance(r, ELInstance):
                    v = self._try_dunder(r, '__neg__', [])
                    if v is not _MISSING:
                        return v
                    raise _type_error(f"bad operand type for unary -: '{r.cls.name}'")
                if r is None:
                    raise _type_error("bad operand type for unary -: 'NoneType'")
                return -r
            if expr.op == "+":
                if isinstance(r, ELInstance):
                    v = self._try_dunder(r, '__pos__', [])
                    if v is not _MISSING:
                        return v
                    raise _type_error(f"bad operand type for unary +: '{r.cls.name}'")
                if r is None:
                    raise _type_error("bad operand type for unary +: 'NoneType'")
                return +r
            if expr.op == "not":
                return not self.truthy(r)
            if expr.op == "~":
                if isinstance(r, ELInstance):
                    v = self._try_dunder(r, '__invert__', [])
                    if v is not _MISSING:
                        return v
                    raise _type_error(f"bad operand type for unary ~: '{r.cls.name}'")
                if not isinstance(r, int):
                    raise _type_error(f"bad operand type for unary ~: '{_display_type_name(r)}'")
                return ~r
            raise RuntimeErrorEL(f"Unknown unary operator {expr.op}")
        from .ast_nodes import ChainedComparison as _ChainedComparison
        if isinstance(expr, _ChainedComparison):
            # `a < b <= c`: evaluate each operand exactly once, then
            # short-circuit pairwise comparisons left to right (matching
            # Python's `a < b and b <= c` semantics without the double
            # evaluation of `b`). Each pairwise comparison is delegated
            # to the normal Binary-comparison path (dunder dispatch,
            # NotImplemented handling, etc.) by wrapping the
            # already-evaluated values in Literal nodes.
            left_val = self.eval_expr(expr.operands[0])
            negate_list = getattr(expr, 'negate', None) or [False] * len(expr.ops)
            for i, op in enumerate(expr.ops):
                right_val = self.eval_expr(expr.operands[i + 1])
                pair_result = self.eval_expr(Binary(Literal(left_val), op, Literal(right_val)))
                truth = self.truthy(pair_result)
                if negate_list[i]:
                    truth = not truth
                if not truth:
                    return False
                left_val = right_val
            return True
        if isinstance(expr, Binary):
            # Special-case attr to avoid evaluating right as normal expression beyond literal extraction
            if expr.op == 'attr':
                left_val = self.eval_expr(expr.left)
                if not isinstance(expr.right, Literal):
                    raise RuntimeErrorEL("Internal error: attribute name not literal")
                attr_name = expr.right.value
                # Ensure attr_name is a string
                if not isinstance(attr_name, str):
                    raise RuntimeErrorEL("Attribute name must be a string")
                # Attribute access on Python modules/objects (FFI)
                from .ffi import PythonModule, PythonObject
                if isinstance(left_val, PythonModule):
                    try:
                        return left_val.get_attr(attr_name)
                    except AttributeError as e:
                        raise RuntimeErrorEL(str(e))
                if isinstance(left_val, PythonObject):
                    try:
                        return left_val.get_attr(attr_name)
                    except AttributeError as e:
                        raise RuntimeErrorEL(str(e))
                # Attribute access on module dicts
                if isinstance(left_val, dict):
                    # Scope mappings (globals()/locals()/__globals__) use
                    # real dict methods by attribute even when a key shares
                    # the name - otherwise `globals().get("x")` hits EL's
                    # merged builtin helper named `get` (dict_get) instead
                    # of dict.get. Plain dicts keep key-first lookup.
                    if isinstance(left_val, _ScopeDict) and isinstance(attr_name, str):
                        if callable(getattr(dict, attr_name, None)):
                            return getattr(left_val, attr_name)
                    # module.__dict__ is the module's own live namespace dict
                    if isinstance(left_val, _ModuleDict) and attr_name == '__dict__':
                        return left_val
                    if left_val.get('__is_object_base__') and attr_name not in left_val:
                        # EL's global `object` sentinel - give it the
                        # same class-identity attributes real Python's
                        # `object` exposes (e.g. `C.__mro__[-1].__name__`),
                        # rather than raising "not found" on a plain dict.
                        if attr_name == '__name__' or attr_name == '__qualname__':
                            return 'object'
                        if attr_name == '__mro__':
                            return (left_val,)
                        if attr_name == '__bases__':
                            return ()
                        if attr_name == '__module__':
                            return 'builtins'
                    if attr_name not in left_val:
                        # Attempt lazy submodule import if left is a package
                        parent_name = left_val.get('__name__') if isinstance(left_val, dict) else None
                        if isinstance(parent_name, str) and isinstance(attr_name, str):
                            try:
                                sub_mod = self.load_module(parent_name + '.' + attr_name)
                                # Link into parent for future accesses
                                left_val[attr_name] = sub_mod
                                return left_val[attr_name]
                            except RuntimeErrorEL:
                                pass
                        # A plain EL dict value (not a module namespace) shares
                        # the same Python dict representation, so fall back to
                        # real dict methods (get/pop/clear/items/...) by name
                        # when the key itself isn't present - this is what lets
                        # `d.clear()`/`d.get(k)` work via dot-call syntax, the
                        # same way native list methods already do below.
                        if isinstance(attr_name, str) and hasattr(left_val, attr_name):
                            return getattr(left_val, attr_name)
                        raise _attribute_error(f"Attribute '{attr_name}' not found")
                    return left_val[attr_name]
                # Attribute access on instances
                if isinstance(left_val, ELInstance):
                    if not isinstance(attr_name, str):
                        raise RuntimeErrorEL("Invalid attribute name")
                    # __getattribute__ intercepts every plain `obj.attr`
                    # access from EL source (not internal interpreter
                    # lookups, to avoid recursion through its own body
                    # and interference with method/property resolution).
                    if not (attr_name.startswith('__') and attr_name.endswith('__')):
                        try:
                            ga = self._try_dunder(left_val, '__getattribute__', [attr_name])
                        except (RuntimeErrorEL, AttributeError) as e:
                            if not _is_attribute_error(e):
                                raise
                            # CPython treats an AttributeError raised by
                            # __getattribute__ as "lookup failed" and dispatches
                            # __getattr__ immediately (without retrying normal
                            # lookup).
                            r = self._try_dunder(left_val, '__getattr__', [attr_name])
                            if r is not _MISSING:
                                return r
                            raise
                        if ga is not _MISSING:
                            return ga
                    try:
                        attr_value = left_val.get_attr(attr_name)
                        # Handle property descriptor access
                        if isinstance(attr_value, _PropertyAccessor):
                            # Invoke the property getter
                            from .builtins import PropertyDescriptor, CachedPropertyDescriptor
                            prop = attr_value.prop
                            if not isinstance(prop, PropertyDescriptor):
                                raise RuntimeErrorEL("Internal error: _PropertyAccessor with non-PropertyDescriptor")
                            if prop.fget is None:
                                raise _attribute_error(f"property '{attr_name}' has no getter")
                            # Call the getter - it should be a Function bound to the instance
                            if isinstance(prop.fget, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)):
                                # Determine which binding function to use
                                if isinstance(prop.fget, AsyncFunction):
                                    bound_getter = bind_async_function(prop.fget, attr_value.instance, attr_value.owner_class)
                                else:
                                    bound_getter = bind_function(prop.fget, attr_value.instance, attr_value.owner_class)  # type: ignore
                                # Call with empty args (self is already bound)
                                result = bound_getter(self, [])
                            elif callable(prop.fget):
                                # Python callable or other callable
                                result = prop.fget(attr_value.instance)
                            else:
                                raise RuntimeErrorEL(f"property getter for '{attr_name}' is not callable (type: {type(prop.fget).__name__})")
                            if isinstance(prop, CachedPropertyDescriptor):
                                inst = attr_value.instance
                                if inst.fields is None:
                                    inst.fields = {}
                                inst.fields[attr_name] = result
                            return result
                        return attr_value
                    except (RuntimeErrorEL, AttributeError) as e:
                        if not _is_attribute_error(e):
                            raise
                        # Fallback: if a special __outer_self__ dict was injected (to emulate super), use it.
                        cur_env = self.env
                        while cur_env is not None:
                            if '__outer_self__' in cur_env.values:
                                outer = cur_env.values['__outer_self__']
                                if isinstance(outer, dict) and attr_name in outer:
                                    return outer[attr_name]
                                break
                            cur_env = cur_env.parent
                        # Fallback: dispatch __getattr__ if the class defines one,
                        # mirroring Python's "only called when normal lookup fails".
                        r = self._try_dunder(left_val, '__getattr__', [attr_name])
                        if r is not _MISSING:
                            return r
                        raise
                # Attribute access on classes (class attributes / methods)
                if isinstance(left_val, ELClass):
                    if not isinstance(attr_name, str):
                        raise RuntimeErrorEL("Invalid attribute name")
                    try:
                        return left_val.get_attr(attr_name)
                    except RuntimeErrorEL as e:
                        raise e
                # Attribute access on super proxy
                if isinstance(left_val, ELSuper):
                    if not isinstance(attr_name, str):
                        raise RuntimeErrorEL("Invalid attribute name")
                    attr_value = left_val.get_attr(attr_name)
                    if isinstance(attr_value, _PropertyAccessor):
                        from .builtins import PropertyDescriptor
                        prop = attr_value.prop
                        if not isinstance(prop, PropertyDescriptor):
                            raise RuntimeErrorEL("Internal error: _PropertyAccessor with non-PropertyDescriptor")
                        if prop.fget is None:
                            raise _attribute_error(f"property '{attr_name}' has no getter")
                        if isinstance(prop.fget, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)):
                            if isinstance(prop.fget, AsyncFunction):
                                bound_getter = bind_async_function(prop.fget, attr_value.instance, attr_value.owner_class)
                            else:
                                bound_getter = bind_function(prop.fget, attr_value.instance, attr_value.owner_class)  # type: ignore
                            return bound_getter(self, [])
                        elif callable(prop.fget):
                            return prop.fget(attr_value.instance)
                        else:
                            raise RuntimeErrorEL(f"property getter for '{attr_name}' is not callable (type: {type(prop.fget).__name__})")
                    return attr_value
                # __qualname__ on EL callables: Python itself forbids a
                # property literally named __qualname__ on a class (type
                # creation requires it to stay a str), so it can't use
                # the same mixin property as __name__ - handled here
                # instead, with the same override-via-assignment support
                # (f.__qualname__ = ... lands in vars(f) like any other
                # instance attribute on these plain dataclasses).
                if isinstance(left_val, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)) and attr_name == '__qualname__':
                    overrides = vars(left_val)
                    if '_qualname_override' in overrides:
                        return overrides['_qualname_override']
                    if '__qualname__' in overrides:
                        return overrides['__qualname__']
                    return left_val.__name__
                # __module__: real Python functions get the name of the
                # module they were defined in ('__main__' for top-level
                # script code) - previously unhandled, so `hasattr`
                # fell through to Python's own real attribute lookup on
                # the Function dataclass, leaking 'el.interpreter' (the
                # module Function itself is implemented in).
                if isinstance(left_val, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)) and attr_name == '__module__':
                    overrides = vars(left_val)
                    if '__module__' in overrides:
                        return overrides['__module__']
                    return getattr(self, 'current_module_name', None) or '__main__'
                # __globals__: real Python's module-global namespace dict
                # a function closes over - mapped here to this
                # interpreter's own top-level globals (EL has one global
                # namespace per Interpreter, not per-module), previously
                # unhandled entirely.
                if isinstance(left_val, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)) and attr_name == '__globals__':
                    return self.globals.values
                # __code__.co_argcount: a minimal proxy (not a real
                # CodeType) just enough to support introspection like
                # `fn.__code__.co_argcount`, computed the same way the
                # call-arity check above does (positional params minus
                # keyword-only ones).
                if isinstance(left_val, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)) and attr_name == '__code__':
                    return _code_proxy_for(left_val)
                # __defaults__: a tuple of the default values for the
                # trailing positional parameters that have one, in
                # declaration order (real Python's own shape) - computed
                # from the same _default_exprs mapping (param name ->
                # already-evaluated default value) FuncDef/Lambda attach
                # at def-time, previously exposed nowhere at all.
                if isinstance(left_val, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)) and attr_name == '__defaults__':
                    defaults_map = getattr(left_val, '_default_exprs', None) or {}
                    params = getattr(left_val, 'params', []) or []
                    kwonly_count = getattr(left_val, 'kwonly_count', 0) or 0
                    positional_params = params[:len(params) - kwonly_count] if kwonly_count else params
                    vals = [defaults_map[p] for p in positional_params if p in defaults_map]
                    return tuple(vals) if vals else None
                # __kwdefaults__: a {name: value} dict of defaults for the
                # keyword-only parameters (those after a bare '*'), the
                # mirror image of __defaults__ above.
                if isinstance(left_val, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)) and attr_name == '__kwdefaults__':
                    defaults_map = getattr(left_val, '_default_exprs', None) or {}
                    params = getattr(left_val, 'params', []) or []
                    kwonly_count = getattr(left_val, 'kwonly_count', 0) or 0
                    kwonly_params = params[len(params) - kwonly_count:] if kwonly_count else []
                    result = {p: defaults_map[p] for p in kwonly_params if p in defaults_map}
                    return result if result else None
                # Attribute access on a builtin-type wrapper (e.g. `str`,
                # `int`, or a bare-callable-but-`_python_type`-tagged
                # global like `bytes`/`list`/`set`/`tuple`/`frozenset`) for
                # its own classmethods/staticmethods, such as
                # `str.maketrans(...)` or `bytes.fromhex(...)`.
                if callable(left_val) and not isinstance(left_val, type):
                    python_type = getattr(left_val, '_python_type', None)
                    # When left_val is itself a PythonFunction wrapper
                    # (e.g. el/stdlib/datetime.py's `date`/`datetime`
                    # bare functions tagged with _python_type, accessed
                    # as date.fromisoformat), that attribute lookup goes
                    # through PythonFunction.__getattr__, which re-wraps
                    # the real type as another PythonFunction instead of
                    # returning it raw - unwrap one level so the
                    # isinstance check below still recognizes it.
                    from .ffi import PythonFunction as _PyFuncForType
                    if isinstance(python_type, _PyFuncForType):
                        python_type = python_type.py_func
                    # _python_type is always a real Python type when
                    # legitimately tagged (list/dict/str/.../bytearray
                    # in builtins.py) - checking isinstance(..., type)
                    # here (not just `is not None`) matters for a
                    # permissive object like unittest.mock.Mock, whose
                    # __getattr__ never raises AttributeError and would
                    # otherwise make getattr(..., '_python_type', None)
                    # return a bogus auto-created child Mock instead of
                    # None, hijacking every subsequent attribute lookup
                    # (e.g. `mock_obj.called`) through that child mock's
                    # own same-named attribute instead of the real one.
                    if isinstance(python_type, type) and hasattr(python_type, attr_name):
                        return getattr(python_type, attr_name)
                # type(x) on a non-ELInstance value (a plain list, a real
                # Python exception like KeyError, etc.) returns a bare
                # Python type-name string rather than a real class object
                # (see builtin_type) - so `type(x).__name__`, the common
                # idiom for getting an exception's class name out of an
                # `except ... as e:` handler, must treat that string as
                # already being the name rather than erroring.
                if isinstance(left_val, str) and attr_name == '__name__':
                    return left_val
                # `e.__class__` on a caught EL exception must match
                # `type(e)` (both resolve to the EL ExceptionClass) -
                # the generic `hasattr`/`getattr` fallback just below
                # would otherwise return the real Python _ExceptionValue
                # wrapper class itself, since every object has a real
                # `__class__` attribute that bypasses __getattr__.
                if isinstance(left_val, _ExceptionValue) and attr_name == '__class__':
                    return left_val._exc_dict.get('__type__')
                # Attribute access on Python built-in objects (lists, etc.)
                if hasattr(left_val, attr_name):
                    return getattr(left_val, attr_name)
                if isinstance(left_val, _ExceptionValue):
                    # A missing attribute on a caught EL exception (e.g.
                    # `e.foobar` or `e.value` on a non-StopIteration)
                    # must raise a catchable AttributeError like real
                    # Python's "<Type> object has no attribute", not the
                    # generic untyped "Left side of '.' must be..." error.
                    _et = left_val._exc_dict.get('__type__')
                    if isinstance(_et, type):
                        _ename = _et.__name__
                    else:
                        _ename = getattr(_et, 'name', None) or type(_et).__name__
                    raise _attribute_error(f"'{_ename}' object has no attribute '{attr_name}'")
                if isinstance(left_val, (list, dict, tuple, set, frozenset, str, bytes, bytearray, int, float, complex)):
                    raise _attribute_error(f"'{type(left_val).__name__}' object has no attribute '{attr_name}'")
                raise RuntimeErrorEL("Left side of '.' must be a module, class, or instance")

            # Short-circuit evaluation for 'and' and 'or'
            if expr.op == "and":
                l = self.eval_expr(expr.left)
                if not self.truthy(l):
                    return l  # Short-circuit: return left if falsy
                return self.eval_expr(expr.right)  # Return right value

            if expr.op == "or":
                l = self.eval_expr(expr.left)
                if self.truthy(l):
                    return l  # Short-circuit: return left if truthy
                return self.eval_expr(expr.right)  # Return right value

            # For all other operators, evaluate both sides
            l = self.eval_expr(expr.left)
            r = self.eval_expr(expr.right)
            op = expr.op

            aug_op = getattr(expr, 'aug_op', None)
            if aug_op and not isinstance(l, ELInstance):
                inplace = self._try_builtin_aug_assign(op, l, r)
                if inplace is not _MISSING:
                    return inplace

            # Arithmetic and comparison operators
            if op == "+":
                return l + r
            if op == "-":
                return l - r
            if op == "*":
                return l * r
            if op == "/":
                return l / r
            if op == "//":
                return l // r
            if op == "%":
                return l % r
            if op == "**":
                return l ** r
            if op == "==":
                return l == r
            if op == "!=":
                return l != r
            if op == "<":
                return l < r
            if op == "<=":
                return l <= r
            if op == ">":
                return l > r
            if op == ">=":
                return l >= r
            if op in ("|", "&", "^", "<<", ">>") and (isinstance(l, ELInstance) or isinstance(r, ELInstance)):
                _BIT_DUNDER = {'|': '__or__', '&': '__and__', '^': '__xor__',
                               '<<': '__lshift__', '>>': '__rshift__'}
                _BIT_RDUNDER = {'|': '__ror__', '&': '__rand__', '^': '__rxor__',
                                '<<': '__rlshift__', '>>': '__rrshift__'}
                aug_op = getattr(expr, 'aug_op', None)
                if aug_op and isinstance(l, ELInstance):
                    v = self._try_dunder(l, aug_op, [r])
                    if v is not _MISSING and v is not NotImplemented:
                        return v
                tried_reflected = False
                if self._right_has_reflected_priority(l, r, _BIT_RDUNDER[op], require_different=True):
                    tried_reflected = True
                    v = self._try_dunder(r, _BIT_RDUNDER[op], [l])
                    if v is not _MISSING and v is not NotImplemented:
                        return v
                if isinstance(l, ELInstance):
                    v = self._try_dunder(l, _BIT_DUNDER[op], [r])
                    if v is not _MISSING and v is not NotImplemented:
                        return v
                if isinstance(r, ELInstance) and not tried_reflected:
                    v = self._try_dunder(r, _BIT_RDUNDER[op], [l])
                    if v is not _MISSING and v is not NotImplemented:
                        return v
                raise _type_error(f"unsupported operand type(s) for {op}: '{_display_type_name(l)}' and '{_display_type_name(r)}'")
            if op == "|":
                # Dict union operator (Python 3.9+). Plain `dict` only -
                # a dict *subclass* (e.g. collections.Counter) may define
                # its own `|`/`update` semantics (Counter.update() adds
                # counts instead of replacing them, so reusing this path
                # for it would silently give the same result as `+`
                # instead of Counter's real element-wise max) - let it
                # fall through to the native `l | r` call below instead.
                if type(l) is dict and type(r) is dict:
                    result = l.copy()
                    result.update(r)
                    return result
                # Bitwise OR for integers
                if isinstance(l, int) and isinstance(r, int):
                    return l | r
                # PEP 604 union type hint (`int | str`): not enforced
                # anywhere, but still eagerly evaluated as part of a
                # function's __annotations__, so it must not crash. A
                # plain tuple of the real types is returned, which is
                # also directly usable as isinstance()'s second argument,
                # unlike Python's own types.UnionType (not worth
                # replicating here since EL never enforces annotations).
                l_type = getattr(l, '_python_type', None) if (callable(l) and not isinstance(l, type)) else (l if isinstance(l, (type, ELClass)) else None)
                r_type = getattr(r, '_python_type', None) if (callable(r) and not isinstance(r, type)) else (r if isinstance(r, (type, ELClass)) else None)
                if l_type is not None and r_type is not None:
                    l_parts = l_type if isinstance(l_type, tuple) else (l_type,)
                    r_parts = r_type if isinstance(r_type, tuple) else (r_type,)
                    return l_parts + r_parts
                # Fallback for other types (e.g., sets)
                try:
                    return l | r
                except TypeError:
                    raise _type_error(f"unsupported operand type(s) for |: '{_display_type_name(l)}' and '{_display_type_name(r)}'")
            if op == "&":
                if isinstance(l, int) and isinstance(r, int):
                    return l & r
                try:
                    return l & r
                except TypeError:
                    raise _type_error(f"unsupported operand type(s) for &: '{_display_type_name(l)}' and '{_display_type_name(r)}'")
            if op == "^":
                if isinstance(l, int) and isinstance(r, int):
                    return l ^ r
                try:
                    return l ^ r
                except TypeError:
                    raise _type_error(f"unsupported operand type(s) for ^: '{_display_type_name(l)}' and '{_display_type_name(r)}'")
            if op == "<<":
                if not isinstance(l, int) or not isinstance(r, int):
                    raise _type_error(f"unsupported operand type(s) for <<: '{_display_type_name(l)}' and '{_display_type_name(r)}'")
                if r < 0:
                    raise _value_error("negative shift count")
                return l << r
            if op == ">>":
                if not isinstance(l, int) or not isinstance(r, int):
                    raise _type_error(f"unsupported operand type(s) for >>: '{_display_type_name(l)}' and '{_display_type_name(r)}'")
                if r < 0:
                    raise _value_error("negative shift count")
                return l >> r
            if op == "in":
                # dispatch __contains__ on the right operand
                _r = self._try_dunder(r, '__contains__', [l])
                if _r is not _MISSING:
                    # `in` always produces a bool in Python: coerce the
                    # __contains__ return value through truthiness (which
                    # also honors an EL object's own __bool__), instead of
                    # returning the raw value (e.g. 1 instead of True).
                    return self.truthy(_r)
                if isinstance(r, (ELInstance, ELClass)):
                    # Fall back to __iter__, like Python does when __contains__
                    # is missing but the object is iterable. Also covers
                    # `member in EnumClass` - an ELClass itself (not an
                    # instance) has no __contains__, but supports
                    # __iter__ (e.g. iterating an Enum's members), the
                    # same way `list(Color)` already worked.
                    iterable = self._to_iterable(r)
                    if iterable is not None:
                        return any(l == v for v in iterable)
                try:
                    return l in r
                except TypeError as e:
                    # Real Python's own message (e.g. "argument of type
                    # 'int' is not a container or iterable") is already
                    # exactly right - re-raise as a catchable TypeError
                    # instead of wrapping it in a generic, uncatchable
                    # RuntimeErrorEL with an added "Membership error: " prefix.
                    raise _type_error(str(_fixup_unhashable_elinstance_error(e, l)))
                except Exception as e:
                    raise RuntimeErrorEL(f"Membership error: {e}")
            if op == "is":
                return l is r
            if op == 'attr':
                # attribute access: left must be module dict
                if not isinstance(l, dict):
                    raise RuntimeErrorEL("Left side of '.' must be a module (dict)")
                attr_name = r
                if attr_name not in l:
                    raise _attribute_error(f"Attribute '{attr_name}' not found")
                return l[attr_name]
            raise RuntimeErrorEL(f"Unknown binary operator {op}")
        # 'not in' is parsed as Unary('not', Binary('in')) and handled by the above branches
        # Handle AssignExpr (walrus operator)
        if isinstance(expr, AssignExpr):
            # Evaluate the value
            value = self.eval_expr(expr.value)
            # Use assign_walrus() to match Python scoping:
            # walrus variables skip block scopes and are created in enclosing function/class/module scope
            self.env.assign_walrus(expr.name, value)
            # Return the value (assignment expressions evaluate to the assigned value)
            return value

        # Handle ConditionalExpr (ternary operator: true_value if condition else false_value)
        if isinstance(expr, ConditionalExpr):
            condition_value = self.eval_expr(expr.condition)
            if self.truthy(condition_value):
                return self.eval_expr(expr.true_value)
            else:
                return self.eval_expr(expr.false_value)

        # Handle Lambda expression: build an anonymous Function closing over the current env
        if isinstance(expr, Lambda):
            from .ast_nodes import Return as _Return, Block as _Block
            body_block = _Block([_Return(expr.body, expr.line)])
            fn = Function(name="<lambda>", params=list(expr.params), body=body_block, closure=self.env)
            # A lambda's body is always a single expression, never a
            # statement sequence, so it can never have a docstring -
            # but without setting this explicitly, .__doc__ fell through
            # to Function's dataclass-generated class-level __doc__ (a
            # garbage constructor-signature string), the same bug just
            # fixed for def/class.
            fn.__doc__ = None
            fn.vararg = expr.vararg
            fn.kwvar = expr.kwvar
            if hasattr(expr, 'kwonly_count'):
                fn.kwonly_count = expr.kwonly_count
            if hasattr(expr, 'posonly_count'):
                fn.posonly_count = expr.posonly_count
            default_exprs = getattr(expr, '_default_exprs', None)
            if default_exprs:
                # Evaluated once, now (see the matching FuncDef comment).
                fn._default_exprs = {k: self.eval_expr(v) for k, v in default_exprs.items()}
            return fn

        # Handle Yield expression
        if isinstance(expr, Yield):
            # Evaluate the value to yield (if any)
            value = self.eval_expr(expr.value) if expr.value else None
            gen_channel = getattr(self, '_gen_channel', None)
            if gen_channel is not None:
                # Real suspension: hand the value to the consumer and
                # block until resumed via next()/send()/throw()/close().
                return gen_channel._do_yield(self, value)
            if hasattr(self, '_generator_yields') and self._generator_yields is not None:
                # Eager-collection mode (comprehensions, async generators)
                self._generator_yields.append(value)
                return None  # Yield expressions evaluate to None in collection mode
            else:
                # Signal the generator to yield this value (old behavior - shouldn't happen)
                raise YieldSignal(value)

        if isinstance(expr, YieldFrom):
            # Evaluate the delegate
            delegate = self.eval_expr(expr.delegate)
            if isinstance(delegate, ELInstance):
                delegate = self._to_iterable(delegate)
            gen_channel = getattr(self, '_gen_channel', None)
            if gen_channel is not None:
                # Use iter()/next() rather than a plain `for` loop so the
                # delegate's StopIteration.value (its `return <value>`, if
                # any) can be captured - Python's own `yield from`
                # expression evaluates to that value, but a `for` loop
                # silently discards it.
                last = None
                it = iter(delegate)
                started = False
                resume_kind = 'next'  # 'next' | 'send' | 'throw'
                resume_payload = None
                while True:
                    try:
                        # Forward whatever the outer consumer did last
                        # (send a value in, or throw an exception in)
                        # into the delegate too - plain next(it) would
                        # always resume it with None/nothing, silently
                        # dropping sent values (e.g. `x = yield 1` inside
                        # the delegate would see x is None even after
                        # `g.send("hi")`) and never offering the delegate
                        # a chance to handle a thrown-in exception itself.
                        if not started:
                            val = next(it)
                            started = True
                        elif resume_kind == 'throw':
                            if hasattr(it, 'throw'):
                                val = it.throw(resume_payload)
                            else:
                                raise resume_payload
                        elif resume_kind == 'send' and hasattr(it, 'send'):
                            val = it.send(resume_payload)
                        else:
                            val = next(it)
                    except StopIteration as stop:
                        last = stop.value
                        break
                    try:
                        last = gen_channel._do_yield(self, val)
                        resume_kind, resume_payload = 'send', last
                    except BaseException as exc:
                        resume_kind, resume_payload = 'throw', exc
                return last
            # Check if we're in a generator context
            if hasattr(self, '_generator_yields') and self._generator_yields is not None:
                # Iterate the delegate and yield each value
                ret_val = None
                it = iter(delegate)
                while True:
                    try:
                        val = next(it)
                    except StopIteration as stop:
                        ret_val = stop.value
                        break
                    self._generator_yields.append(val)
                return ret_val
            else:
                raise RuntimeErrorEL("'yield from' outside generator")

        if isinstance(expr, Await):
            # Check if we're in an async context
            if self._in_async_context:
                # We shouldn't be here - eval_expr_async should be used instead
                raise RuntimeErrorEL("await expression in async context must use async execution path")

            # Check if the awaited expression is an async comprehension
            is_async_comp = False
            if isinstance(expr.expr, (ListComprehension, DictComprehension, SetComprehension)):
                comp = expr.expr
                if comp.is_async or any(clause.is_async for clause in comp.extra_clauses):
                    is_async_comp = True

            if is_async_comp:
                # Need to run async comprehension in async context
                async def _run_async_comp():
                    return await self.eval_expr_async(expr.expr)

                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    # No event loop running, create one
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                return loop.run_until_complete(_run_async_comp())

            # Evaluate the expression to get a coroutine or awaitable
            coro = self.eval_expr(expr.expr)
            if not (iscoroutine(coro) or hasattr(coro, '__await__')):
                raise _await_type_error(coro)
            # Run the coroutine and return its result
            # This requires an event loop
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                # No event loop running, create one
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            return loop.run_until_complete(coro)
        if isinstance(expr, Call):
            cal = self.eval_expr(expr.callee)
            if isinstance(expr, Call):
                base_positionals: List[Any] = []
                star_items_lists: List[List[Any]] = []
                # Evaluate star args first into lists in order
                for sa in getattr(expr, 'star_args', []) or []:
                    seq_val = self.eval_expr(sa)
                    if isinstance(seq_val, ELInstance):
                        seq_val = self._to_iterable(seq_val)
                    if seq_val is None or not hasattr(seq_val, '__iter__'):
                        raise _type_error(
                            f"argument after * must be an iterable, not {_display_type_name(seq_val)}"
                        )
                    star_items_lists.append(list(cast(Iterable[Any], seq_val)))
                star_iter = iter(star_items_lists)
                from .ast_nodes import Var as _Var
                for a in expr.args:
                    if isinstance(a, _Var) and a.name == "__STAR_SENTINEL__":
                        items = next(star_iter, [])
                        base_positionals.extend(items)
                    else:
                        base_positionals.append(self.eval_expr(a))
                positional = base_positionals
                kw_evaluated: Dict[str, Any] = {}
                for name, aexpr in expr.kw_args:
                    if name in kw_evaluated:
                        raise _type_error(f"Duplicate keyword argument '{name}'")
                    kw_evaluated[name] = self.eval_expr(aexpr)
                # kw ** unpack
                for ksa in getattr(expr, 'kw_star_args', []) or []:
                    mapping = self.eval_expr(ksa)
                    if not isinstance(mapping, dict):
                        raise _type_error(
                            f"argument after ** must be a mapping, not {_display_type_name(mapping)}"
                        )
                    for k, v in mapping.items():
                        if not isinstance(k, str):
                            raise _type_error("keywords must be strings")
                        if k in kw_evaluated:
                            raise _type_error(f"Duplicate keyword '{k}' in ** unpacking")
                        kw_evaluated[k] = v
                if isinstance(cal, Function):
                    if kw_evaluated:
                        # Check for positional-only parameter violations
                        posonly_count = getattr(cal, 'posonly_count', 0)
                        if posonly_count > 0:
                            posonly_params = cal.params[:posonly_count]
                            offending = [p for p in posonly_params if p in kw_evaluated]
                            if offending:
                                raise _type_error(_posonly_kwarg_error(cal, offending))
                        # Check for conflicts between positional and keyword arguments
                        # (params after a vararg/keyword-only marker are never
                        # filled positionally, so exclude them here too)
                        kwonly_count = getattr(cal, 'kwonly_count', 0)
                        max_positional = len(cal.params) - kwonly_count
                        num_positional = len(positional)
                        for i in range(min(num_positional, max_positional)):
                            param_name = cal.params[i]
                            if param_name in kw_evaluated:
                                raise _type_error(f"Duplicate parameter '{param_name}' (passed both positionally and as keyword)")
                        # Store keyword arguments for Function.__call__ to process
                        # It will fill them into the correct parameter positions
                        setattr(cal, '_pending_kw_values', kw_evaluated)
                        # Separate kwvar-only items if **kwargs exists
                        if getattr(cal, 'kwvar', None):
                            # Parameters that aren't in the function signature go to **kwargs
                            kwvar_items = {}
                            for k in list(kw_evaluated.keys()):
                                if k not in cal.params:
                                    kwvar_items[k] = kw_evaluated.pop(k)
                            if kwvar_items:
                                setattr(cal, '_pending_kw_capture', kwvar_items)
                        else:
                            # No **kwargs, so all keyword args must match parameters
                            invalid = [k for k in kw_evaluated.keys() if k not in cal.params]
                            if invalid:
                                unexpected = ", ".join(invalid)
                                raise _type_error(f"Unexpected keyword args: {unexpected}")
                    if getattr(cal, 'vararg', None):
                        setattr(cal, 'vararg', getattr(cal, 'vararg'))
                    # Push frame
                    fn_name = cal.name or '<lambda>'
                    call_line = getattr(expr, 'line', 0)
                    self.call_stack.append((fn_name, call_line, self.current_file_name))
                    try:
                        return cal(self, positional)
                    except UserExceptionEL: raise
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                    finally:
                        self.call_stack.pop()
                # AsyncFunction support - same as Function but returns a coroutine
                if isinstance(cal, AsyncFunction):
                    if kw_evaluated:
                        # Check for positional-only parameter violations
                        posonly_count = getattr(cal, 'posonly_count', 0)
                        if posonly_count > 0:
                            posonly_params = cal.params[:posonly_count]
                            offending = [p for p in posonly_params if p in kw_evaluated]
                            if offending:
                                raise _type_error(_posonly_kwarg_error(cal, offending))
                        # Check for conflicts between positional and keyword arguments
                        num_positional = len(positional)
                        for i in range(min(num_positional, len(cal.params))):
                            param_name = cal.params[i]
                            if param_name in kw_evaluated:
                                raise _type_error(f"Duplicate parameter '{param_name}' (passed both positionally and as keyword)")
                        # Store keyword arguments for AsyncFunction.__call__ to process
                        setattr(cal, '_pending_kw_values', kw_evaluated)
                        # Separate kwvar-only items if **kwargs exists
                        if getattr(cal, 'kwvar', None):
                            # Parameters that aren't in the function signature go to **kwargs
                            kwvar_items = {}
                            for k in list(kw_evaluated.keys()):
                                if k not in cal.params:
                                    kwvar_items[k] = kw_evaluated.pop(k)
                            if kwvar_items:
                                setattr(cal, '_pending_kw_capture', kwvar_items)
                        else:
                            # No **kwargs, so all keyword args must match parameters
                            invalid = [k for k in kw_evaluated.keys() if k not in cal.params]
                            if invalid:
                                unexpected = ", ".join(invalid)
                                raise _type_error(f"Unexpected keyword args: {unexpected}")
                    if getattr(cal, 'vararg', None):
                        setattr(cal, 'vararg', getattr(cal, 'vararg'))
                    # Push frame (coroutine will be returned, not executed yet)
                    fn_name = cal.name or '<async lambda>'
                    call_line = getattr(expr, 'line', 0)
                    self.call_stack.append((fn_name, call_line, self.current_file_name))
                    try:
                        coro = cal(self, positional)
                        return coro
                    except UserExceptionEL: raise
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                    finally:
                        self.call_stack.pop()
                # AsyncGeneratorFunction support - returns an AsyncGenerator when called
                if isinstance(cal, AsyncGeneratorFunction):
                    if kw_evaluated:
                        # Same validation as Function/GeneratorFunction:
                        # positional-only params can't be passed by keyword,
                        # positional-only+keyword duplicates are rejected,
                        # keyword-only params stay keyword-only (never
                        # appended positionally), and **kwargs captures
                        # extra keywords.
                        posonly_count = getattr(cal, 'posonly_count', 0)
                        if posonly_count > 0:
                            offending = [p for p in cal.params[:posonly_count] if p in kw_evaluated]
                            if offending:
                                raise _type_error(_posonly_kwarg_error(cal, offending))
                        kwonly_count = getattr(cal, 'kwonly_count', 0)
                        max_positional = len(cal.params) - kwonly_count
                        for i in range(min(len(positional), max_positional)):
                            param_name = cal.params[i]
                            if param_name in kw_evaluated:
                                raise _type_error(
                                    f"Duplicate parameter '{param_name}' (passed both positionally and as keyword)"
                                )
                        if getattr(cal, 'kwvar', None):
                            kwvar_items = {k: v for k, v in kw_evaluated.items() if k not in cal.params}
                            for k in kwvar_items:
                                kw_evaluated.pop(k)
                            if kwvar_items:
                                setattr(cal, '_pending_kw_capture', kwvar_items)
                        else:
                            invalid = [k for k in kw_evaluated.keys() if k not in cal.params]
                            if invalid:
                                unexpected = ", ".join(invalid)
                                raise _type_error(f"Unexpected keyword args: {unexpected}")
                        setattr(cal, '_pending_kw_values', kw_evaluated)
                    if getattr(cal, 'vararg', None):
                        setattr(cal, 'vararg', getattr(cal, 'vararg'))
                    # Push frame (generator will be returned)
                    fn_name = cal.name or '<async generator>'
                    call_line = getattr(expr, 'line', 0)
                    self.call_stack.append((fn_name, call_line, self.current_file_name))
                    try:
                        gen = cal(self, positional)
                        return gen
                    except UserExceptionEL: raise
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                    finally:
                        self.call_stack.pop()
                # GeneratorFunction support - returns a Generator when called
                if isinstance(cal, GeneratorFunction):
                    if kw_evaluated:
                        # Mirror the Function-call kwarg handling: let
                        # _ensure_started fill named/keyword-only params by
                        # name via _pending_kw_values, rather than injecting
                        # them into `positional` by index (which breaks as
                        # soon as a vararg is present, since params after it
                        # don't correspond to positional slots at all).
                        posonly_count = getattr(cal, 'posonly_count', 0)
                        if posonly_count > 0:
                            offending = [p for p in cal.params[:posonly_count] if p in kw_evaluated]
                            if offending:
                                raise _type_error(_posonly_kwarg_error(cal, offending))
                        kwonly_count = getattr(cal, 'kwonly_count', 0)
                        max_positional = len(cal.params) - kwonly_count
                        for i in range(min(len(positional), max_positional)):
                            param_name = cal.params[i]
                            if param_name in kw_evaluated:
                                raise _type_error(
                                    f"Duplicate parameter '{param_name}' (passed both positionally and as keyword)"
                                )
                        if getattr(cal, 'kwvar', None):
                            kwvar_items = {k: v for k, v in kw_evaluated.items() if k not in cal.params}
                            for k in kwvar_items:
                                kw_evaluated.pop(k)
                            if kwvar_items:
                                setattr(cal, '_pending_kw_capture', kwvar_items)
                        else:
                            invalid = [k for k in kw_evaluated.keys() if k not in cal.params]
                            if invalid:
                                unexpected = ", ".join(invalid)
                                raise _type_error(f"Unexpected keyword args: {unexpected}")
                        setattr(cal, '_pending_kw_values', kw_evaluated)
                    if getattr(cal, 'vararg', None):
                        setattr(cal, 'vararg', getattr(cal, 'vararg'))
                    # Push frame (generator will be returned)
                    fn_name = cal.name or '<generator>'
                    call_line = getattr(expr, 'line', 0)
                    self.call_stack.append((fn_name, call_line, self.current_file_name))
                    try:
                        gen = cal(self, positional)
                        return gen
                    except UserExceptionEL: raise
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                    finally:
                        self.call_stack.pop()
                # BuiltinFunction support
                if isinstance(cal, BuiltinFunction):
                    if kw_evaluated:
                        setattr(cal, '_pending_kw_capture', kw_evaluated)
                    try:
                        return cal(self, positional)
                    except (UserExceptionEL, ReturnSignal, BreakSignal, ContinueSignal,
                            TypeError, KeyError, IndexError, ValueError, AttributeError,
                            ZeroDivisionError, OverflowError, OSError, NotImplementedError):
                        raise
                    except UserExceptionEL: raise
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                # Python FFI support
                from .ffi import PythonFunction, PythonMethod, PythonClass
                if isinstance(cal, (PythonFunction, PythonMethod, PythonClass)):
                    try:
                        return cal(self, positional, kw_evaluated)
                    except UserExceptionEL: raise
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                # EL class construction: call with interpreter and evaluated args
                from .interpreter import ELClass as _ELClass  # type: ignore
                if isinstance(cal, _ELClass):
                    try:
                        return cal(self, positional, kw_evaluated)
                    except UserExceptionEL: raise
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                # property()/staticmethod()/classmethod() are real
                # Python callables (so they fall into the generic
                # `callable(cal)` branch below), but their __call__ uses
                # EL's (interp, args) convention, not a plain Python
                # call signature, the same as Function/PythonFunction/
                # etc. above - needed so e.g. `property(fget)` works as
                # a direct call, not just applied via `@property`.
                from .builtins import PropertyDescriptor as _PropDesc, StaticMethodDescriptor as _StaticDesc, ClassMethodDescriptor as _ClsDesc
                if isinstance(cal, (_PropDesc, _StaticDesc, _ClsDesc)):
                    try:
                        if isinstance(cal, _PropDesc):
                            return cal(self, positional, kw_evaluated)
                        return cal(self, positional)
                    except UserExceptionEL: raise
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                if callable(cal):
                    # A bare real-Python callable bound directly as a
                    # module attribute (e.g. `ZipFile = _zipfile_module.
                    # ZipFile`), rather than wrapped in PythonFunction/
                    # PythonClass above - unlike those, nothing converts
                    # an EL-native file-like object (io.BytesIO()) before
                    # it reaches here, so e.g. zipfile.ZipFile(buf, 'w')
                    # saw the raw ELInstance and its own internal
                    # `self.fp.tell()` calls failed outright. Only
                    # file-like ELInstance arguments are swapped for
                    # their _ELFileAdapter (via el_to_python's own
                    # ELInstance branch) here - every other argument is
                    # passed through completely unchanged, since this
                    # branch is reached by many callables (real Python
                    # dunders like object.__eq__, sort/comparison key
                    # functions, ...) that need the actual EL value
                    # (identity, __lt__ dispatch, etc.), not a
                    # universally Python-converted one.
                    from .ffi import el_to_python as _el_to_python, _el_file_adapter as _el_file_adapter_of
                    def _maybe_file_adapter(v):
                        if isinstance(v, ELInstance):
                            adapted = _el_file_adapter_of(v)
                            if adapted is not None:
                                return adapted
                        return v
                    native_positional = [_maybe_file_adapter(v) for v in positional]
                    if kw_evaluated:
                        try:
                            native_kw = {k: _maybe_file_adapter(self._as_native_callable(v)) for k, v in kw_evaluated.items()}
                            return cal(*native_positional, **native_kw)  # type: ignore
                        except UserExceptionEL: raise
                        except RuntimeErrorEL as e:
                            raise self._augment_error(e)
                        except StopIteration: raise
                        except Exception as e:
                            raise self._augment_error(_wrap_native_exc(e))
                    try:
                        return cal(*native_positional)
                    except UserExceptionEL: raise
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except StopIteration: raise
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                # ELClass call constructs instance
                if isinstance(cal, ELClass):
                    try:
                        return cal(self, positional, kw_evaluated)
                    except Exception as e:
                        raise self._augment_error(_wrap_native_exc(e))
                # Instance call protocol: dispatch to __call__ if defined
                if isinstance(cal, ELInstance):
                    try:
                        call_method = cal.get_attr('__call__', _type_only=True)
                    except RuntimeErrorEL:
                        call_method = _MISSING
                    if call_method is not _MISSING:
                        if kw_evaluated and isinstance(call_method, Function):
                            setattr(call_method, '_pending_kw_values', dict(kw_evaluated))
                            if getattr(call_method, 'kwvar', None):
                                kwvar_items = {k: v for k, v in kw_evaluated.items() if k not in call_method.params}
                                if kwvar_items:
                                    setattr(call_method, '_pending_kw_capture', kwvar_items)
                        return call_method(self, positional)
                # `object()` - EL's global `object` is a plain dict (not
                # an ELClass), so it otherwise fell through every branch
                # above straight to the "Attempted to call non-function"
                # error below. A real Python object() matches real
                # Python's own semantics exactly here: identity-only
                # equality/hash, and no attribute can be set on it.
                if isinstance(cal, dict) and cal.get('__is_object_base__'):
                    return object()
                raise _type_error(f"'{_display_type_name(cal)}' object is not callable")
        if isinstance(expr, Index):
            seq = self.eval_expr(expr.sequence)
            idx = self.eval_expr(expr.index)
            if isinstance(seq, ELInstance):
                r = self._try_dunder(seq, '__getitem__', [idx])
                if r is not _MISSING:
                    return r
                raise _type_error(f"'{seq.cls.name}' object is not subscriptable")
            if isinstance(seq, ELClass):
                # __class_getitem__ (e.g. `Container[int]`, matching
                # Python's generic-class subscript syntax) - implicitly a
                # classmethod even without @classmethod, like Python's
                # own __class_getitem__, so bind `cls` the same way
                # __new__/__init_subclass__ do.
                for cur in _c3_mro(seq):
                    if '__class_getitem__' in cur.attrs:
                        fn = cur.attrs['__class_getitem__']
                        from .builtins import ClassMethodDescriptor as _ClsDesc
                        if isinstance(fn, _ClsDesc):
                            # @classmethod-decorated __class_getitem__ is
                            # stored as a ClassMethodDescriptor - unwrap to
                            # the underlying function so the implicit-cls
                            # binding below applies; previously it hit the
                            # callable(fn) branch with fn(idx), crashing on
                            # ClassMethodDescriptor.__call__(interp, args)
                            # with a missing 'args' argument.
                            fn = fn.func
                        if isinstance(fn, Function):
                            bound = Function(fn.name, fn.params, fn.body, fn.closure)
                            for _attr_name in ("_default_exprs", "vararg", "kwvar", "kwonly_count", "__doc__"):
                                if hasattr(fn, _attr_name):
                                    setattr(bound, _attr_name, getattr(fn, _attr_name))
                            setattr(bound, '_bound_class_only', seq)
                            setattr(bound, '_bound_class', cur)
                            return bound(self, [idx])
                        elif callable(fn):
                            return fn(idx)
                        break
                raise _type_error(f"'{seq.name}' object is not subscriptable")
            if isinstance(idx, ELInstance) and isinstance(seq, (list, tuple, str, bytes, bytearray, memoryview)):
                # __index__ coercion is a *sequence*-indexing protocol
                # (e.g. a custom int-like class used as a list index) -
                # it must NOT apply to dict/set-like targets, where the
                # ELInstance is the lookup key itself (hashed/compared
                # via __hash__/__eq__, not converted to an int). Without
                # this guard, `d[Color.RED]` on a plain (non-int) Enum
                # member raised a bogus TypeError from __index__ (since
                # plain Enum has no int conversion), and for any
                # ELInstance that DOES define __index__ (e.g. a
                # Fraction-like class), `d[key]` would have silently
                # looked up the coerced int instead of the real key.
                r = self._try_dunder(idx, '__index__', [])
                if r is not _MISSING:
                    idx = _check_index_result(r)
            # PEP 585 generic alias syntax on EL's builtin-type callables
            # (e.g. `list[int]`, `dict[str, int]` in a type annotation) -
            # these are bare Python callables tagged with `_python_type`,
            # which themselves support the real `[]` subscript.
            if callable(seq) and not isinstance(seq, type) and hasattr(seq, '_python_type'):
                try:
                    return seq._python_type[idx]
                except Exception as e:
                    raise RuntimeErrorEL(str(e))
            try:
                return seq[idx]
            except (KeyError, IndexError, TypeError) as e:
                # str(e) already matches Python's own message for each of
                # these (e.g. IndexError's is "list index out of range")
                # - a "Indexing error: " prefix here just added noise not
                # present in Python's own output. KeyError is special:
                # its own str() already applies repr() to the missing
                # key, so re-wrapping that *string* as the reconstructed
                # KeyError's arg (in _el_pytype_binding_value) would repr
                # it a second time - the raw key itself must be kept as
                # the original message so reconstruction gets KeyError(key)
                # instead of KeyError(repr(key)).
                err = RuntimeErrorEL(str(e))
                err.el_pytype = type(e)
                if isinstance(e, KeyError) and e.args:
                    err._original_message = e.args[0]
                raise err
            except Exception as e:
                raise RuntimeErrorEL(str(e))
        if isinstance(expr, SliceExpr):
            seq = self.eval_expr(expr.sequence)
            start = self.eval_expr(expr.start) if expr.start is not None else None
            end = self.eval_expr(expr.end) if expr.end is not None else None
            step = self.eval_expr(expr.step) if expr.step is not None else None
            if isinstance(seq, ELInstance):
                r = self._try_dunder(seq, '__getitem__', [slice(start, end, step)])
                if r is not _MISSING:
                    return r
                raise _type_error(f"'{seq.cls.name}' object is not subscriptable")
            start, end, step = self._slice_bound(start), self._slice_bound(end), self._slice_bound(step)
            try:
                return seq[slice(start, end, step)]
            except Exception as e:
                # Preserve the original exception type/message (e.g. a
                # real ValueError for a zero slice step) instead of an
                # untyped, "Slice error: "-prefixed RuntimeErrorEL that
                # no `except ValueError:`/`except TypeError:` could ever
                # catch.
                raise self._augment_error(_wrap_native_exc(e))
        if isinstance(expr, ListLiteral):
            result_list: List[Any] = []
            for e in expr.elements:
                if isinstance(e, Spread):
                    spread_val = self.eval_expr(e.value)
                    if isinstance(spread_val, ELInstance):
                        spread_val = self._to_iterable(spread_val)
                    elif spread_val is None or not hasattr(spread_val, '__iter__'):
                        raise _type_error(f"Cannot unpack non-iterable with * in list literal (got {type(spread_val).__name__})")
                    result_list.extend(spread_val)
                else:
                    result_list.append(self.eval_expr(e))
            return result_list
        if isinstance(expr, InterpString):
            def _el_str(v):
                if isinstance(v, ELInstance):
                    # Matches Python's f"{v}" (no format spec), which calls
                    # format(v, '') - dispatching to an overridden
                    # __format__ before falling back to __str__/__repr__.
                    r = self._try_dunder(v, '__format__', [""])
                    if r is not _MISSING:
                        if not isinstance(r, str):
                            raise _type_error(f"__format__ must return a str, not {_display_type_name(r)}")
                        return r
                    r = self._try_dunder(v, '__str__', [])
                    if r is not _MISSING:
                        if not isinstance(r, str):
                            raise _type_error(f"__str__ returned non-string (type {_display_type_name(r)})")
                        return r
                    r = self._try_dunder(v, '__repr__', [])
                    if r is not _MISSING:
                        if not isinstance(r, str):
                            raise _type_error(f"__repr__ returned non-string (type {_display_type_name(r)})")
                        return r
                elif isinstance(v, ELClass):
                    # A classmethod __repr__ on the class itself (e.g.
                    # enum.el's Enum.__repr__) must also be honored in
                    # f-strings, matching real Python's EnumMeta.__repr__
                    # making f"{Color}" == "<enum 'Color'>".
                    r = self._try_class_dunder(v, '__repr__', [])
                    if r is not _MISSING:
                        if not isinstance(r, str):
                            raise _type_error(f"__repr__ returned non-string (type {_display_type_name(r)})")
                        return r
                return str(v)
            def _el_repr(v):
                if isinstance(v, ELInstance):
                    r = self._try_dunder(v, '__repr__', [])
                    if r is not _MISSING:
                        if not isinstance(r, str):
                            raise _type_error(f"__repr__ returned non-string (type {_display_type_name(r)})")
                        return r
                    return f"<{v.cls.name} object at {hex(id(v))}>"
                if isinstance(v, ELClass):
                    r = self._try_class_dunder(v, '__repr__', [])
                    if r is not _MISSING:
                        if not isinstance(r, str):
                            raise _type_error(f"__repr__ returned non-string (type {_display_type_name(r)})")
                        return r
                return repr(v)
            out_parts: list[str] = []
            for part in expr.parts:
                if isinstance(part, FormattedValue):
                    val = self.eval_expr(part.value)
                    conversion = getattr(part, 'conversion', None)
                    self_doc = getattr(part, 'self_doc', None)
                    if self_doc:
                        out_parts.append(self_doc)
                        if conversion is None and not part.spec:
                            conversion = 'r'
                    if conversion == 'r':
                        val = _el_repr(val)
                    elif conversion == 's':
                        val = _el_str(val)
                    elif conversion == 'a':
                        val = ascii(val)
                    spec = self._resolve_nested_format_spec(part.spec or "")
                    if isinstance(val, ELInstance):
                        r = self._try_dunder(val, '__format__', [spec])
                        if r is not _MISSING:
                            if not isinstance(r, str):
                                raise _type_error(f"__format__ must return a str, not {_display_type_name(r)}")
                            out_parts.append(r)
                            continue
                        if not spec:
                            out_parts.append(_el_str(val))
                            continue
                    try:
                        out_parts.append(format(val, spec))
                    except (ValueError, TypeError) as e:
                        # Preserve the original exception type/message (via
                        # _wrap_native_exc) so `except ValueError:`/`except
                        # TypeError:` around an f-string can actually catch
                        # this, matching real Python - previously always
                        # raised an untyped, differently-worded
                        # RuntimeErrorEL that neither except clause matched.
                        raise self._augment_error(_wrap_native_exc(e))
                else:
                    val = self.eval_expr(part)
                    out_parts.append(_el_str(val))
            return "".join(out_parts)
        if isinstance(expr, ListComprehension):  # type: ignore[misc]
            # Check if this is an async comprehension
            list_comp = cast(ListComprehension, expr)
            if list_comp.is_async or any(clause.is_async for clause in list_comp.extra_clauses):
                # Must execute in async context
                raise RuntimeErrorEL("Async comprehensions can only be used in async context (use 'await [... async for ...]')")

            # Single shared comprehension scope: closures created in the
            # body must late-bind to the loop variable like Python rather
            # than capturing a separate Env per iteration.
            comp_env = Env(self.env, is_block_scope=True, is_comp_scope=True)

            def run_lclauses(idx: int) -> List[Any]:
                if idx == -1:
                    iterable_val = self.eval_expr(list_comp.iterable)
                    if isinstance(iterable_val, (ELInstance, ELClass)):
                        iterable_val = self._to_iterable(iterable_val)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise _iteration_type_error(iterable_val)
                    out: List[Any] = []
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = comp_env
                        self._define_comp_var(loop_env, list_comp.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if list_comp.condition is not None and not self.truthy(self.eval_expr(list_comp.condition)):
                                continue
                            if len(list_comp.extra_clauses) > 0:
                                out.extend(run_lclauses(0))
                            else:
                                out.append(self.eval_expr(list_comp.expr))
                        finally:
                            self.env = prev_env
                    return out
                else:
                    clause = list_comp.extra_clauses[idx]
                    iterable_val = self.eval_expr(clause.iterable)
                    if isinstance(iterable_val, (ELInstance, ELClass)):
                        iterable_val = self._to_iterable(iterable_val)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise _iteration_type_error(iterable_val)
                    out: List[Any] = []
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = comp_env
                        self._define_comp_var(loop_env, clause.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if clause.condition is not None and not self.truthy(self.eval_expr(clause.condition)):
                                continue
                            if idx + 1 < len(list_comp.extra_clauses):
                                out.extend(run_lclauses(idx + 1))
                            else:
                                out.append(self.eval_expr(list_comp.expr))
                        finally:
                            self.env = prev_env
                    return out

            return run_lclauses(-1)
        if isinstance(expr, DictComprehension):  # type: ignore[misc]
            # Check if this is an async comprehension
            dict_comp = cast(DictComprehension, expr)
            if dict_comp.is_async or any(clause.is_async for clause in dict_comp.extra_clauses):
                # Must execute in async context
                raise RuntimeErrorEL("Async comprehensions can only be used in async context (use 'await {...: ... async for ...}')")

            comp_env = Env(self.env, is_block_scope=True, is_comp_scope=True)

            def run_dclauses(idx: int) -> Dict[Any, Any]:
                if idx == -1:
                    iterable_val = self.eval_expr(dict_comp.iterable)
                    if isinstance(iterable_val, (ELInstance, ELClass)):
                        iterable_val = self._to_iterable(iterable_val)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise _iteration_type_error(iterable_val)
                    out: Dict[Any, Any] = {}
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = comp_env
                        self._define_comp_var(loop_env, dict_comp.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if dict_comp.condition is not None and not self.truthy(self.eval_expr(dict_comp.condition)):
                                continue
                            if len(dict_comp.extra_clauses) > 0:
                                nested = run_dclauses(0)
                                out.update(nested)
                            else:
                                k = self.eval_expr(dict_comp.key)
                                out[k] = self.eval_expr(dict_comp.value)
                        finally:
                            self.env = prev_env
                    return out
                else:
                    clause = dict_comp.extra_clauses[idx]
                    iterable_val = self.eval_expr(clause.iterable)
                    if isinstance(iterable_val, (ELInstance, ELClass)):
                        iterable_val = self._to_iterable(iterable_val)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise _iteration_type_error(iterable_val)
                    out: Dict[Any, Any] = {}
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = comp_env
                        self._define_comp_var(loop_env, clause.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if clause.condition is not None and not self.truthy(self.eval_expr(clause.condition)):
                                continue
                            if idx + 1 < len(dict_comp.extra_clauses):
                                nested = run_dclauses(idx + 1)
                                out.update(nested)
                            else:
                                k = self.eval_expr(dict_comp.key)
                                out[k] = self.eval_expr(dict_comp.value)
                        finally:
                            self.env = prev_env
                    return out

            return run_dclauses(-1)
        if isinstance(expr, SetComprehension):  # type: ignore[misc]
            # Check if this is an async comprehension
            set_comp = cast(SetComprehension, expr)
            if set_comp.is_async or any(clause.is_async for clause in set_comp.extra_clauses):
                # Must execute in async context
                raise RuntimeErrorEL("Async comprehensions can only be used in async context (use 'await {... async for ...}')")

            comp_env = Env(self.env, is_block_scope=True, is_comp_scope=True)

            def run_sclauses(idx: int) -> set[Any]:
                if idx == -1:
                    iterable_val = self.eval_expr(set_comp.iterable)
                    if isinstance(iterable_val, (ELInstance, ELClass)):
                        iterable_val = self._to_iterable(iterable_val)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise _iteration_type_error(iterable_val)
                    out: set[Any] = set()
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = comp_env
                        self._define_comp_var(loop_env, set_comp.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if set_comp.condition is not None and not self.truthy(self.eval_expr(set_comp.condition)):
                                continue
                            if len(set_comp.extra_clauses) > 0:
                                out |= run_sclauses(0)
                            else:
                                out.add(self.eval_expr(set_comp.expr))
                        finally:
                            self.env = prev_env
                    return out
                else:
                    clause = set_comp.extra_clauses[idx]
                    iterable_val = self.eval_expr(clause.iterable)
                    if isinstance(iterable_val, (ELInstance, ELClass)):
                        iterable_val = self._to_iterable(iterable_val)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise _iteration_type_error(iterable_val)
                    out: set[Any] = set()
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = comp_env
                        self._define_comp_var(loop_env, clause.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if clause.condition is not None and not self.truthy(self.eval_expr(clause.condition)):
                                continue
                            if idx + 1 < len(set_comp.extra_clauses):
                                out |= run_sclauses(idx + 1)
                            else:
                                out.add(self.eval_expr(set_comp.expr))
                        finally:
                            self.env = prev_env
                    return out

            return run_sclauses(-1)
        if isinstance(expr, GeneratorExpression):  # type: ignore[misc]
            # Generator expressions create a Generator object (lazy evaluation)
            gen_expr = cast(GeneratorExpression, expr)
            if gen_expr.is_async or any(clause.is_async for clause in gen_expr.extra_clauses):
                # Async generator expression - would need AsyncGenerator
                raise RuntimeErrorEL("Async generator expressions not yet supported")

            # Create an anonymous generator function that yields the values
            # We'll create a Generator object using the comprehension logic
            from .ast_nodes import Block, ExprStmt, Yield, FuncDef

            # Build the generator body: for loops with yields
            # For simplicity, we'll use the same approach as our upfront collection
            # but wrapped in a Generator object
            def create_genexpr_generator() -> Any:
                """Create a Generator that yields values from the generator expression"""
                values: List[Any] = []
                comp_env = Env(self.env, is_block_scope=True, is_comp_scope=True)

                def run_gclauses(idx: int) -> None:
                    if idx == -1:
                        iterable_val = self.eval_expr(gen_expr.iterable)
                        if isinstance(iterable_val, (ELInstance, ELClass)):
                            iterable_val = self._to_iterable(iterable_val)
                        if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                            raise _iteration_type_error(iterable_val)
                        for v in cast(Iterable[Any], iterable_val):
                            loop_env = comp_env
                            self._define_comp_var(loop_env, gen_expr.var, v)
                            prev_env = self.env
                            try:
                                self.env = loop_env
                                if gen_expr.condition is not None and not self.truthy(self.eval_expr(gen_expr.condition)):
                                    continue
                                if len(gen_expr.extra_clauses) > 0:
                                    run_gclauses(0)
                                else:
                                    values.append(self.eval_expr(gen_expr.expr))
                            finally:
                                self.env = prev_env
                    else:
                        clause = gen_expr.extra_clauses[idx]
                        iterable_val = self.eval_expr(clause.iterable)
                        if isinstance(iterable_val, (ELInstance, ELClass)):
                            iterable_val = self._to_iterable(iterable_val)
                        if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                            raise _iteration_type_error(iterable_val)
                        for v in cast(Iterable[Any], iterable_val):
                            loop_env = comp_env
                            self._define_comp_var(loop_env, clause.var, v)
                            prev_env = self.env
                            try:
                                self.env = loop_env
                                if clause.condition is not None and not self.truthy(self.eval_expr(clause.condition)):
                                    continue
                                if idx + 1 < len(gen_expr.extra_clauses):
                                    run_gclauses(idx + 1)
                                else:
                                    values.append(self.eval_expr(gen_expr.expr))
                            finally:
                                self.env = prev_env

                # KNOWN LIMITATION: despite this function's name and the
                # "lazy evaluation" comment above, this collects every
                # value eagerly right now (unlike the real, thread-based
                # Generator class, which genuinely suspends at each
                # yield) - so side effects in the generator expression's
                # body all run immediately, and any()/all()/next() never
                # get to short-circuit, and an infinite source hangs
                # forever instead of working lazily. A real fix would
                # reuse Generator's thread-suspension machinery, but a
                # first attempt at that (one real OS thread per genexpr
                # instantiation) caused a severe slowdown/near-hang in
                # hot-loop code that creates many short-lived generator
                # expressions, so it was reverted rather than shipped.
                run_gclauses(-1)

                # Create a Python generator that yields from the collected values
                def py_gen():
                    for val in values:
                        yield val

                # Create a minimal Generator-like object
                class GenExprGenerator:
                    def __init__(self):
                        self._python_gen = py_gen()
                        self._exhausted = False

                    def __iter__(self):
                        return self

                    def __next__(self):
                        try:
                            return next(self._python_gen)
                        except StopIteration:
                            self._exhausted = True
                            raise

                    def __repr__(self):
                        return f"<generator object <genexpr> at {hex(id(self))}>"

                return GenExprGenerator()

            return create_genexpr_generator()
        if isinstance(expr, DictLiteral):
            result: Dict[Any, Any] = {}
            for k, v in expr.entries:
                if k is None:
                    spread = self.eval_expr(v)
                    if not isinstance(spread, dict):
                        raise _type_error(f"'{_display_type_name(spread)}' object is not a mapping")
                    result.update(spread)
                else:
                    key = self.eval_expr(k)
                    try:
                        result[key] = self.eval_expr(v)
                    except TypeError as e:
                        raise _fixup_unhashable_elinstance_error(e, key)
            return result
        if isinstance(expr, SetLiteral):
            result_set: set = set()
            for e in expr.elements:
                if isinstance(e, Spread):
                    spread_val = self.eval_expr(e.value)
                    if isinstance(spread_val, ELInstance):
                        spread_val = self._to_iterable(spread_val)
                    elif spread_val is None or not hasattr(spread_val, '__iter__'):
                        raise _type_error(f"Cannot unpack non-iterable with * in set literal (got {type(spread_val).__name__})")
                    result_set.update(spread_val)
                else:
                    item = self.eval_expr(e)
                    try:
                        result_set.add(item)
                    except TypeError as ex:
                        raise _fixup_unhashable_elinstance_error(ex, item)
            return result_set
        if isinstance(expr, TupleLiteral):
            tuple_items: List[Any] = []
            for e in expr.elements:
                if isinstance(e, Spread):
                    spread_val = self.eval_expr(e.value)
                    if isinstance(spread_val, ELInstance):
                        spread_val = self._to_iterable(spread_val)
                    elif spread_val is None or not hasattr(spread_val, '__iter__'):
                        raise _type_error(f"Cannot unpack non-iterable with * in tuple literal (got {type(spread_val).__name__})")
                    tuple_items.extend(spread_val)
                elif isinstance(e, StarPattern):
                    # A bare `*name` used in an expression (value) context,
                    # e.g. `(*t1, 3, 4)`, is a spread of that variable's
                    # value - distinct from `*name` in an assignment target
                    # (pattern) context, which is handled by _bind_pattern
                    # and never reaches eval_expr.
                    spread_val = self.env.get(e.name)
                    if isinstance(spread_val, ELInstance):
                        spread_val = self._to_iterable(spread_val)
                    elif spread_val is None or not hasattr(spread_val, '__iter__'):
                        raise _type_error(f"Cannot unpack non-iterable with * in tuple literal (got {type(spread_val).__name__})")
                    tuple_items.extend(spread_val)
                else:
                    tuple_items.append(self.eval_expr(e))
            return tuple(tuple_items)
        raise RuntimeErrorEL(f"Unknown expression {expr}")

    def _invoke_el_callable_native(self, fn: Any, args: List[Any], kwargs: Optional[Dict[str, Any]] = None) -> Any:
        """Invoke an EL-side callable using EL's own calling convention,
        forwarding keyword arguments for every callable kind:
        - PythonFunction/PythonMethod take kwargs as a third positional dict
        - BuiltinFunction reads them from _pending_kw_capture
        - ELClass takes kwargs as its third argument
        - EL Function-family objects read named params from
          _pending_kw_values and **kwargs from _pending_kw_capture.
        """
        from .ffi import PythonFunction, PythonMethod
        kw = dict(kwargs or {})
        if isinstance(fn, ELInstance):
            try:
                call_fn = fn.get_attr('__call__', _type_only=True)
            except RuntimeErrorEL:
                raise _type_error(f"'{fn.cls.name}' object is not callable")
            return self._invoke_el_callable_native(call_fn, args, kwargs)
        if isinstance(fn, (PythonFunction, PythonMethod)):
            return fn(self, list(args), kw)
        if isinstance(fn, BuiltinFunction):
            if kw:
                fn._pending_kw_capture = kw
            return fn(self, list(args))
        if isinstance(fn, ELClass):
            return fn(self, list(args), kw)
        if isinstance(fn, (Function, GeneratorFunction, AsyncFunction, AsyncGeneratorFunction)):
            if kw:
                params = list(getattr(fn, 'params', ()) or ())
                posonly_count = getattr(fn, 'posonly_count', 0)
                kwonly_count = getattr(fn, 'kwonly_count', 0)
                max_positional = len(params) - kwonly_count
                for i in range(min(len(args), max_positional)):
                    if params[i] in kw:
                        raise TypeError(
                            f"{getattr(fn, 'name', None) or 'function'}() got multiple values for argument '{params[i]}'")
                offending = [name for name in params[:posonly_count] if name in kw]
                if offending:
                    raise TypeError(_posonly_kwarg_error(fn, offending))
                remaining = dict(kw)
                kwvar_name = getattr(fn, 'kwvar', None)
                if kwvar_name:
                    extra = {k: v for k, v in remaining.items() if k not in params}
                    for k in extra:
                        remaining.pop(k)
                    if extra:
                        fn._pending_kw_capture = extra
                invalid = [k for k in remaining if k not in params]
                if invalid:
                    raise TypeError(f"got an unexpected keyword argument {invalid[0]!r}")
                if remaining:
                    fn._pending_kw_values = remaining
            return fn(self, list(args))
        return fn(*args, **kw)

    def _as_native_callable(self, v: Any) -> Any:
        """Wrap an EL callable (Function/BuiltinFunction/GeneratorFunction/
        AsyncFunction/ELClass) so it can be invoked as a plain Python
        callable, for when it's handed to a native Python API (e.g.
        list.sort(key=...)) that calls it with the native `fn(*args)`
        convention rather than EL's `fn(interp, args)` convention.
        Keyword arguments are forwarded too (previously a bare
        `lambda *a: ...` rejected **kwargs and dropped them)."""
        if isinstance(v, ELInstance):
            # An ELInstance defining __call__ is not natively callable
            # from Python's perspective (ELInstance has no __call__ on
            # the Python side), so native APIs that just check
            # callable(v) or invoke v() would reject it otherwise.
            try:
                v.get_attr('__call__', _type_only=True)
            except RuntimeErrorEL:
                return v
            def _native(*a, **kw):
                return self._invoke_el_callable_native(v, list(a), kw)
            _native._el_original_callable = v  # type: ignore[attr-defined]
            return _native
        if isinstance(v, (Function, BuiltinFunction, GeneratorFunction, AsyncFunction, AsyncGeneratorFunction, ELClass)):
            def _native(*a, **kw):
                return self._invoke_el_callable_native(v, list(a), kw)
            _native._el_original_callable = v  # type: ignore[attr-defined]
            return _native
        return v

    def _define_comp_var(self, env, var, value):
        if isinstance(var, tuple):
            values = list(value)
            if len(values) != len(var):
                if len(values) > len(var):
                    raise _value_error(
                        f"too many values to unpack (expected {len(var)}, got {len(values)})"
                    )
                raise _value_error(
                    f"not enough values to unpack (expected {len(var)}, got {len(values)})"
                )
            for name, v in zip(var, values):
                # Each element may itself be a nested sub-pattern (e.g.
                # "a, (b, c) for a, (b, c) in ...") rather than a plain
                # name, so recurse the same way a nested tuple on the
                # left of '=' does.
                self._define_comp_var(env, name, v)
        else:
            env.define(var, value)

    def _resolve_nested_format_spec(self, spec: str) -> str:
        """Resolve nested replacement fields in an f-string format spec,
        e.g. f"{name:>{width}}" where the spec itself is "{width}". Each
        '{expr}' inside the spec is evaluated against the current
        environment and substituted with its string value."""
        if '{' not in spec:
            return spec
        from .lexer import Lexer as _L
        out = []
        i = 0
        n = len(spec)
        while i < n:
            ch = spec[i]
            if ch == '{':
                j = i + 1
                depth = 1
                while j < n and depth > 0:
                    if spec[j] == '{':
                        depth += 1
                    elif spec[j] == '}':
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                if j >= n or spec[j] != '}':
                    out.append(ch)
                    i += 1
                    continue
                inner_src = spec[i + 1:j]
                inner_tokens = _L(inner_src).lex()
                from .parser import Parser as _P
                inner_expr = _P(inner_tokens).expression()
                val = self.eval_expr(inner_expr)
                out.append(str(val))
                i = j + 1
            else:
                out.append(ch)
                i += 1
        return "".join(out)

    def _resolve_property_accessor(self, attr_value: Any, attr_name: str) -> Any:
        """Given whatever ELInstance.get_attr() returned, invoke the
        getter if it's a _PropertyAccessor marker (get_attr() itself is
        lazy: it only resolves *which* descriptor applies, deferring
        actual invocation to the caller) and return the computed value;
        otherwise return it unchanged. Shared by normal `obj.attr`
        access (eval_expr's Binary 'attr' case) and the hasattr()/
        getattr() builtins (_el_get_attr), which previously skipped this
        entirely - returning the raw _PropertyAccessor marker object
        itself instead of the property's actual value, and (more
        importantly) never invoking the getter at all, so an exception
        a property getter raised could never surface through
        hasattr()/getattr()."""
        if not isinstance(attr_value, _PropertyAccessor):
            return attr_value
        from .builtins import PropertyDescriptor, CachedPropertyDescriptor
        prop = attr_value.prop
        if not isinstance(prop, PropertyDescriptor):
            raise RuntimeErrorEL("Internal error: _PropertyAccessor with non-PropertyDescriptor")
        if prop.fget is None:
            raise _attribute_error(f"property '{attr_name}' has no getter")
        if isinstance(prop.fget, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction)):
            if isinstance(prop.fget, AsyncFunction):
                bound_getter = bind_async_function(prop.fget, attr_value.instance, attr_value.owner_class)
            else:
                bound_getter = bind_function(prop.fget, attr_value.instance, attr_value.owner_class)  # type: ignore
            result = bound_getter(self, [])
        elif callable(prop.fget):
            result = prop.fget(attr_value.instance)
        else:
            raise RuntimeErrorEL(f"property getter for '{attr_name}' is not callable (type: {type(prop.fget).__name__})")
        if isinstance(prop, CachedPropertyDescriptor):
            inst = attr_value.instance
            if inst.fields is None:
                inst.fields = {}
            inst.fields[attr_name] = result
        return result

    def _apply_decorator(self, decorator: Any, target: Any) -> Any:
        """Apply a single @decorator to a freshly-defined function/class,
        dispatching an ELInstance decorator (one whose class defines
        __call__) the same way a normal `decorator(target)` call would -
        previously this only accepted Python-callable()-true values
        (ELClass/Function/BuiltinFunction/...), so an instance of a
        callable *class* used as a decorator (e.g. a stateful rate
        limiter) wrongly raised "Decorator must be callable", even
        though calling it directly as `decorator(target)` works fine."""
        if isinstance(decorator, ELInstance):
            r = self._try_dunder(decorator, '__call__', [target])
            if r is not _MISSING:
                return r
            raise _type_error(f"'{decorator.cls.name}' object is not callable")
        if callable(decorator):
            from .ffi import PythonFunction, PythonMethod, PythonClass
            if isinstance(decorator, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction, BuiltinFunction, ELClass, PythonFunction, PythonMethod, PythonClass)) or getattr(decorator, '_el_decorator_convention', False):
                return decorator(self, [target])
            # A genuinely raw, unwrapped native Python callable (e.g. a
            # bound builtin method like `registry.append` used directly
            # as `@registry.append`) doesn't follow EL's own
            # (interp, args) calling convention - call it plainly.
            return decorator(target)
        raise _type_error(f"'{_display_type_name(decorator)}' object is not callable")

    def _try_class_dunder(self, cls: Any, name: str, args: List[Any]) -> Any:
        """Call a classmethod dunder (e.g. `__len__`) declared directly on an
        ELClass (not one of its instances) - matching Python's metaclass
        dunders (EnumMeta.__len__ for `len(SomeEnum)`, etc.), which EL has
        no metaclass to represent, so classmethod dunders on the class body
        itself are the closest equivalent. Returns the _MISSING sentinel
        when `cls` isn't an ELClass or declares no such classmethod."""
        if not isinstance(cls, ELClass):
            return _MISSING
        from .builtins import ClassMethodDescriptor as _ClsDesc
        for cur in _c3_mro(cls):
            if name in cur.attrs:
                fn = cur.attrs[name]
                is_classmethod = isinstance(fn, _ClsDesc)
                if is_classmethod:
                    fn = fn.func
                if not is_classmethod:
                    # A plain instance method (the overwhelmingly common
                    # case, e.g. NamedTuple's `def __repr__(): ... self...`)
                    # is not a metaclass-level dunder - binding it with just
                    # `cls` (no `self`) would crash on any `self` reference
                    # in its body. Only an explicit @classmethod dunder
                    # declared directly on the class (e.g. Enum.__repr__)
                    # qualifies as the EnumMeta-style hook this helper
                    # exists for.
                    return _MISSING
                if isinstance(fn, Function):
                    bound = Function(fn.name, fn.params, fn.body, fn.closure)
                    for attr_name in ("_default_exprs", "vararg", "kwvar", "kwonly_count", "__doc__"):
                        if hasattr(fn, attr_name):
                            setattr(bound, attr_name, getattr(fn, attr_name))
                    setattr(bound, '_bound_class_only', cls)
                    setattr(bound, '_bound_class', cur)
                    return bound(self, args)
                elif callable(fn):
                    return fn(*args)
                return _MISSING
        return _MISSING

    def _try_dunder(self, obj: Any, name: str, args: List[Any]) -> Any:
        """Call obj.__<name>__ with args if it exists; return _MISSING sentinel otherwise."""
        if not isinstance(obj, ELInstance):
            return _MISSING
        try:
            # CPython special-method lookup bypasses the instance __dict__
            # and consults only the type's MRO.
            method = obj.get_attr(name, _type_only=True)
        except RuntimeErrorEL:
            return _MISSING
        return method(self, args)

    def _class_mro_attr(self, cls, name):
        """Raw attribute value for `name` along an ELClass's C3 MRO (the
        first class that defines it), or _MISSING if none does."""
        for c in _c3_mro(cls):
            if name in c.attrs:
                return c.attrs[name]
        return _MISSING

    def _right_has_reflected_priority(self, left, right, rname, require_different=False):
        """CPython's subclass rule for binary/comparison operator dispatch.

        For arithmetic/bitwise/matmul (require_different=True): if
        type(right) is a proper subclass of type(left) and provides a
        *different* implementation of the reflected dunder `rname` than
        type(left) does, right's reflected method is tried BEFORE left's
        non-reflected method. E.g. A.__add__ exists and B(A) overrides
        __radd__ -> A() + B() calls B.__radd__.
        For rich comparisons (require_different=False): the reflected
        comparison of ANY proper-subclass right operand has priority
        (e.g. E.__lt__ exists, F(E) inherits it: E() < F() calls F.__gt__),
        matching Python's data-model rule for rich comparisons.
        """
        if not (isinstance(left, ELInstance) and isinstance(right, ELInstance)):
            return False
        lcls, rcls = left.cls, right.cls
        if lcls is rcls or lcls not in _c3_mro(rcls):
            return False
        if not require_different:
            return True
        return self._class_mro_attr(rcls, rname) is not self._class_mro_attr(lcls, rname)

    def _slice_bound(self, v: Any) -> Any:
        """A slice bound may itself be a custom int-like ELInstance
        (defining __index__) rather than a plain int/None - matching
        Python's own slice bounds, which go through __index__
        (PySlice_GetIndices), not a plain isinstance(int) check."""
        if isinstance(v, ELInstance):
            r = self._try_dunder(v, '__index__', [])
            if r is not _MISSING:
                return _check_index_result(r)
        return v

    def _to_iterable(self, obj: Any) -> Any:
        """Convert an ELInstance with __iter__ to a Python iterable; pass-through otherwise."""
        if isinstance(obj, (ELInstance, ELClass)):
            make_iter = None
            e = self.env
            while e is not None:
                if hasattr(e, '_el_make_iterable'):
                    make_iter = e._el_make_iterable
                    break
                e = getattr(e, 'parent', None)
            if make_iter is None:
                raise RuntimeErrorEL("Object is not iterable")
            return make_iter(obj, self)
        return obj

    def truthy(self, v: Any) -> bool:
        if isinstance(v, ELInstance):
            r = self._try_dunder(v, '__bool__', [])
            if r is not _MISSING:
                if not isinstance(r, bool):
                    # Real Python's bool()/truthiness requires __bool__
                    # to return an actual bool, not merely something
                    # bool()-coercible - silently coercing it (as
                    # `bool(r)` did) masked a __bool__ bug that real
                    # Python would catch immediately.
                    raise _type_error(f"__bool__ should return bool, returned {_display_type_name(r)}")
                return r
            r = self._try_dunder(v, '__len__', [])
            if r is not _MISSING:
                # Same validation as len() (builtins._len_impl): real
                # Python's truthiness goes through PyObject_Size when
                # __bool__ is absent, so a bad __len__ return value
                # (non-int or negative) raises TypeError/ValueError
                # rather than silently being bool()-coerced.
                if not isinstance(r, int) or isinstance(r, bool):
                    raise _type_error(
                        f"'{_display_type_name(r)}' object cannot be interpreted as an integer"
                    )
                if r < 0:
                    raise _value_error("__len__() should return >= 0")
                return bool(r)
            return True
        return bool(v)

    def _augment_error(self, err: RuntimeErrorEL) -> RuntimeErrorEL:
        # If already has traceback text, avoid duplicating
        if len(err.args) > 0 and '\nTraceback (most recent call last):' in err.args[0]:
            return err
        tb_lines = ["Traceback (most recent call last):"]
        for name, line, file in self.call_stack:
            if line:
                tb_lines.append(f"  File {file}, in {name} (line {line})")
            else:
                tb_lines.append(f"  File {file}, in {name}")
        # If no call frames (top-level), include current file and last stmt line
        if not self.call_stack:
            if self.last_stmt_line:
                tb_lines.append(f"  File {self.current_file_name}, in <module> (line {self.last_stmt_line})")
            else:
                tb_lines.append(f"  File {self.current_file_name}, in <module>")
        # Optionally include a simple code frame for the current file/line
        codeframe: list[str] = []
        line_no = self.last_stmt_line
        file = self.current_file_name
        if line_no and isinstance(file, str) and file not in ("<script>", "<stdin>"):
            try:
                src_lines = self._source_line_cache.get(file)
                if src_lines is None:
                    with open(file, 'r', encoding='utf-8') as f:
                        src_lines = f.read().splitlines()
                        self._source_line_cache[file] = src_lines
                # Show +/- 1 line of context
                start = max(1, line_no - 1)
                end = min(len(src_lines), line_no + 1)
                for i in range(start, end + 1):
                    prefix = '>' if i == line_no else ' '
                    # Guard for 1-based index
                    text = src_lines[i-1] if 1 <= i <= len(src_lines) else ''
                    codeframe.append(f"{prefix} {i:4d} | {text}")
            except Exception:
                pass
        msg = err.args[0] if err.args else "Runtime error"
        parts = tb_lines
        if codeframe:
            parts.append("")
            parts.extend(codeframe)
        parts.append(msg)
        new_msg = "\n".join(parts)
        new_err = RuntimeErrorEL(new_msg)
        pytype = getattr(err, 'el_pytype', None)
        if pytype is not None:
            new_err.el_pytype = pytype
        # Preserve the clean (pre-traceback) message so a later
        # `except X as e:` handler sees just the original message, not
        # this traceback dump meant for top-level error reporting.
        new_err._original_message = getattr(err, '_original_message', msg)
        if hasattr(err, '_original_exception'):
            new_err._original_exception = err._original_exception
        # Preserve explicit chaining (__cause__, e.g. PEP 479's
        # RuntimeError -> StopIteration cause) across the re-wrap.
        err_cause = getattr(err, '__cause__', None)
        if err_cause is not None:
            try:
                new_err.__cause__ = err_cause
            except Exception:
                pass
        return new_err

    # Pattern binding for nested destructuring
    def _assign_index(self, target, index, value):
        """Shared by IndexAssign's exec handler and _bind_pattern (for a
        destructuring target like `d["a"], d["b"] = 1, 2`): assign `value`
        at `target[index]`."""
        if isinstance(target, ELInstance):
            r = self._try_dunder(target, '__setitem__', [index, value])
            if r is not _MISSING:
                return
            raise _type_error(f"'{target.cls.name}' object does not support item assignment")
        if isinstance(index, ELInstance) and isinstance(target, (list, bytearray)):
            # Same guard as the read path above (Index handling): only a
            # sequence (list/bytearray) assignment target treats the
            # index as position-like and coerces it via __index__. A
            # dict target must use the ELInstance as the lookup key
            # itself - coercing it here made `d[Color.RED] = value` for
            # a plain (non-int) Enum member raise a bogus TypeError, and
            # for any ELInstance that DOES define __index__ would have
            # silently stored under the coerced int instead of the key.
            r = self._try_dunder(index, '__index__', [])
            if r is not _MISSING:
                index = _check_index_result(r)
        elif isinstance(index, slice):
            # Each bound may itself be a custom int-like ELInstance - see
            # _slice_bound. Only reached for a real list/bytearray/dict
            # target (not an ELInstance's own __setitem__, which gets
            # the raw unconverted slice, matching the read path).
            index = slice(self._slice_bound(index.start), self._slice_bound(index.stop), self._slice_bound(index.step))
        from .ffi import PythonObject as _PO
        if isinstance(target, (tuple, str, frozenset, bytes)):
            raise _type_error(f"'{type(target).__name__}' object does not support item assignment")
        if not isinstance(target, (list, dict, bytearray, memoryview, _PO)) and not hasattr(type(target), '__setitem__'):
            # Arbitrary Python objects returned raw from FFI calls (e.g.
            # a collections.UserDict instance, since calling a bare
            # Python class in the generic callable branch returns the
            # instance unwrapped) are valid item-assignment targets as
            # long as their type defines __setitem__ - matching Python's
            # own rule, instead of rejecting everything outside the
            # hard-coded list/dict/bytearray/memoryview/PythonObject set.
            raise _type_error(f"'{type(target).__name__}' object does not support item assignment")
        try:
            target[index] = value  # type: ignore[index]
        except TypeError as e:
            raise _type_error(str(e))
        except KeyError as e:
            raise RuntimeErrorEL(f"Cannot assign to index: {e}")

    def _assign_attr(self, target, attr_name, value):
        """Shared by AttrAssign's exec handler and _bind_pattern (for a
        destructuring target like `obj.a, obj.b = 1, 2`): assign `value`
        to `target.attr_name`."""
        if isinstance(target, ELInstance):
            # A class-defined __setattr__ override takes priority over
            # the property-setter protocol below, matching real Python
            # (obj.attr = value always calls type(obj).__setattr__ first;
            # the property's own fset only runs as part of *object's*
            # default __setattr__, which a custom override replaces
            # entirely) - previously the property-descriptor check ran
            # unconditionally, so `obj.some_property = x` on a class with
            # its own __setattr__ raised "property has no setter" instead
            # of ever reaching that override.
            if any('__setattr__' in c.attrs for c in _c3_mro(target.cls)):
                target.set_attr(attr_name, value)
                return
            self._default_set_attr(target, attr_name, value)
            return
        if isinstance(target, ELClass):
            target.set_attr(attr_name, value)
            return
        if isinstance(target, dict):
            target[attr_name] = value
            return
        if isinstance(target, (Function, AsyncFunction, GeneratorFunction, AsyncGeneratorFunction, BuiltinFunction)):
            setattr(target, attr_name, value)
            return
        from .ffi import PythonObject as _PyObj, PythonFunction as _PyFunc
        if isinstance(target, _PyObj):
            target.set_attr(attr_name, value)
            return
        if isinstance(target, _PyFunc):
            target.set_attr(attr_name, value)
            return
        # A bare Python object (e.g. a real `object()` instance,
        # constructed for its real Python no-attributes-settable
        # semantics - see the `object()` call-dispatch case above) -
        # try plain Python setattr(), which raises its own proper,
        # catchable AttributeError when the target has no __dict__,
        # instead of the untyped, uncatchable error below.
        try:
            setattr(target, attr_name, value)
            return
        except AttributeError as e:
            raise self._augment_error(_wrap_native_exc(e))
        except TypeError:
            pass
        raise RuntimeErrorEL("Cannot set attribute on non-object")

    def _default_set_attr(self, obj, attr_name, value):
        """Default attribute-assignment semantics on an ELInstance (what
        object.__setattr__ does once any class-defined __setattr__ override
        has been skipped): invoke a property's setter or a generic data
        descriptor's __set__, otherwise store into the instance's own
        fields (honoring __slots__)."""
        if attr_name == '__class__':
            if not isinstance(value, ELClass):
                raise _type_error("__class__ must be set to a class")
            obj.cls = value
            return
        from .builtins import PropertyDescriptor
        for cur in _c3_mro(obj.cls):
            if attr_name not in cur.attrs:
                continue
            class_val = cur.attrs[attr_name]
            if isinstance(class_val, PropertyDescriptor):
                if class_val.fset is None:
                    raise _attribute_error(f"property '{attr_name}' has no setter")
                if isinstance(class_val.fset, Function):
                    bound_setter = bind_function(class_val.fset, obj, cur)
                    bound_setter(self, [value])
                elif callable(class_val.fset):
                    class_val.fset(obj, value)
                else:
                    raise RuntimeErrorEL(f"property setter for '{attr_name}' is not callable")
                return
            # Generic descriptor protocol: a class attribute that is
            # itself a plain ELInstance defining __set__ (a data
            # descriptor) intercepts assignment instead of writing into
            # the instance's own fields - matching ELInstance.set_attr.
            if isinstance(class_val, ELInstance):
                try:
                    set_fn = class_val.get_attr('__set__', _type_only=True)
                except RuntimeErrorEL:
                    set_fn = None
                if set_fn is not None:
                    set_interp = getattr(obj, '_interp', None) or getattr(class_val, '_interp', None)
                    set_fn(set_interp, [obj, value])
                    return
            break
        if obj.fields is None:
            obj.fields = {}
        if attr_name not in obj.fields:
            obj._check_slots(attr_name)
        obj.fields[attr_name] = value

    def _default_del_attr(self, obj, attr):
        """Default attribute-deletion semantics on an ELInstance (what
        object.__delattr__ does once any class-defined __delattr__ override
        has been skipped): invoke a property's deleter or a generic
        descriptor's __delete__, otherwise remove the instance field."""
        if not isinstance(obj, ELInstance):
            raise _attribute_error(f"Attribute '{attr}' not found")
        from .builtins import PropertyDescriptor as _PropDel
        for cur in _c3_mro(obj.cls):
            if attr not in cur.attrs:
                continue
            class_val = cur.attrs[attr]
            if isinstance(class_val, _PropDel):
                if class_val.fdel is None:
                    raise _attribute_error(f"property '{attr}' has no deleter")
                if isinstance(class_val.fdel, Function):
                    bound_del = bind_function(class_val.fdel, obj, cur)
                    bound_del(self, [])
                elif callable(class_val.fdel):
                    class_val.fdel(obj)
                return
            # Generic descriptor protocol: a class attribute that
            # is itself a plain ELInstance defining __delete__
            # intercepts `del obj.attr` - matching the __get__/
            # __set__ handling in ELInstance.get_attr/set_attr.
            if isinstance(class_val, ELInstance):
                try:
                    del_fn = class_val.get_attr('__delete__', _type_only=True)
                except RuntimeErrorEL:
                    del_fn = None
                if del_fn is not None:
                    del_fn(self, [obj])
                    return
            break
        if obj.fields and attr in obj.fields:
            del obj.fields[attr]
        else:
            raise _attribute_error(f"Attribute '{attr}' not found on instance")

    def _del_attr(self, obj, attr):
        """Shared by `del obj.attr` (DelStmt's exec handler) and the
        delattr() builtin: delete `obj.attr`, honoring a class-defined
        __delattr__ override first and otherwise running the default
        property-deleter / descriptor __delete__ / field-removal path."""
        if isinstance(obj, ELInstance):
            # A class-defined __delattr__ override takes priority over the
            # property/descriptor delete protocol below, matching real
            # Python: `del obj.attr` always calls type(obj).__delattr__
            # first, and the property deleter / descriptor __delete__ only
            # run as part of *object's* default __delattr__ (which a custom
            # override replaces entirely unless it delegates back to it).
            delattr_r = self._try_dunder(obj, '__delattr__', [attr])
            if delattr_r is not _MISSING:
                return
            self._default_del_attr(obj, attr)
        elif isinstance(obj, ELClass):
            # `del C.x` deletes the attribute from the EL class's attrs
            # table. Previously this fell into the generic Python
            # delattr() branch below (ELClass is a Python dataclass with
            # a __dict__), which tried to delete a *Python* attribute
            # named x on the ELClass object and always failed.
            if attr in obj.attrs:
                del obj.attrs[attr]
            else:
                raise _attribute_error(f"Attribute '{attr}' not found")
        elif hasattr(obj, '__dict__'):
            try:
                delattr(obj, attr)
            except AttributeError:
                raise _attribute_error(f"Attribute '{attr}' not found")
        else:
            raise _attribute_error(
                f"'{type(obj).__name__}' object has no attribute '{attr}' and no __dict__ for setting new attributes"
            )

    def _bind_pattern(self, pattern, value):
        from .ast_nodes import TupleLiteral, Var, StarPattern
        if isinstance(pattern, Var):
            self.env.assign(pattern.name, value)
            return
        if isinstance(pattern, Index):
            target = self.eval_expr(pattern.sequence)
            index_val = self.eval_expr(pattern.index)
            self._assign_index(target, index_val, value)
            return
        if isinstance(pattern, Binary) and pattern.op == 'attr':
            if not isinstance(pattern.right, Literal) or not isinstance(pattern.right.value, str):
                raise RuntimeErrorEL("Invalid attribute name in destructuring target")
            target = self.eval_expr(pattern.left)
            self._assign_attr(target, pattern.right.value, value)
            return
        if isinstance(pattern, TupleLiteral):
            if not isinstance(value, (list, tuple)):
                # Like DestructureAssign (the top-level `a, b = x` case),
                # a nested tuple-pattern target accepts any iterable, not
                # just list/tuple.
                if value is None or not hasattr(value, '__iter__'):
                    raise _type_error(f"cannot unpack non-iterable {_display_type_name(value)} object")
                value = list(self._to_iterable(value))
            # Support single star pattern *rest
            star_indices = [i for i,e in enumerate(pattern.elements) if isinstance(e, StarPattern)]
            if len(star_indices) > 1:
                raise RuntimeErrorEL("Multiple * in pattern not allowed")
            if star_indices:
                star_i = star_indices[0]
                pre = pattern.elements[:star_i]
                post = pattern.elements[star_i+1:]
                if len(value) < len(pre)+len(post):
                    raise _value_error(f"not enough values to unpack (expected at least {len(pre)+len(post)}, got {len(value)})")
                # bind pre
                for sub_pat, sub_val in zip(pre, value[:len(pre)]):
                    self._bind_pattern(sub_pat, sub_val)
                # bind star
                star_pat = pattern.elements[star_i]
                rest_count = len(value) - len(pre) - len(post)
                rest_vals = list(value[len(pre):len(pre)+rest_count])
                # star_pat is a StarPattern; guard for clarity
                if isinstance(star_pat, StarPattern):
                    star_tgt = getattr(star_pat, 'target', None)
                    if star_tgt is not None:
                        # Starred attribute/subscript/tuple target
                        # (e.g. `a, *b.x = ...`)
                        self._bind_pattern(star_tgt, rest_vals)
                    else:
                        self.env.assign(star_pat.name, rest_vals)
                else:
                    raise RuntimeErrorEL("Invalid star pattern")
                # bind post
                tail_vals = value[len(pre)+rest_count:]
                for sub_pat, sub_val in zip(post, tail_vals):
                    self._bind_pattern(sub_pat, sub_val)
            else:
                if len(pattern.elements) != len(value):
                    if len(value) > len(pattern.elements):
                        raise _value_error(f"too many values to unpack (expected {len(pattern.elements)}, got {len(value)})")
                    raise _value_error(f"not enough values to unpack (expected {len(pattern.elements)}, got {len(value)})")
                for sub_pat, sub_val in zip(pattern.elements, value):
                    self._bind_pattern(sub_pat, sub_val)
            return
        raise RuntimeErrorEL("Invalid destructuring pattern")

    def _ensure_parent_packages_linked(self, parts: list) -> None:
        """For a dotted import like 'a.b.c', make sure 'a' and 'a.b' are
        each in module_cache and linked to their own parent, loading the
        real module when one exists at that path (e.g. a package that
        has both its own <pkg>.py/.el content AND a same-named
        subdirectory, like 'os' + 'os/path.py') rather than assuming an
        empty namespace placeholder - which would otherwise silently
        shadow that real module's content for a later plain `import a`."""
        parent_name_prev = None
        for i in range(1, len(parts)):
            pname = '.'.join(parts[:i])
            if pname not in self.module_cache:
                try:
                    self.load_module(pname)
                except RuntimeErrorEL:
                    # No real module at this path - namespace-only package.
                    self.module_cache[pname] = _ModuleDict({'__name__': pname})
            if parent_name_prev is not None:
                parent_obj = self.module_cache[parent_name_prev]
                parent_obj[parts[i - 1]] = self.module_cache[pname]
            parent_name_prev = pname

    # Module loading
    def load_module(self, name: str) -> dict:
        if name in self.module_cache:
            return self.module_cache[name]
        import os
        import os as _os
        # Support dotted modules: pkg.mod -> base/pkg/mod.el or base/pkg/mod/__init__.el
        parts = name.split('.')
        path_found = None
        base_found = None
        is_python_module = False

        # Build candidate base search paths for this specific import.
        # Default: use interpreter-level search path.
        bases_to_search = list(self.module_search_path)

        # Per-module pure overlay opt-in: EL_PURE_STD_<TOPLEVEL>=1
        # Example: EL_PURE_STD_MATH=1 will prefer el/pure_stdlib/math.el
        pure_stdlib_path = os.path.join(os.path.dirname(__file__), 'pure_stdlib')
        if _os.path.isdir(pure_stdlib_path):
            top = parts[0].upper() if parts else ''
            if top:
                key = f'EL_PURE_STD_{top}'
                if _os.getenv(key, '0') in ('1', 'true', 'True', 'yes', 'on'):
                    # Prepend pure_stdlib so it’s preferred for this import
                    # Avoid duplicates while preserving order
                    bases_to_search = ['.'] + [b for b in [pure_stdlib_path] if b not in bases_to_search] + [b for b in bases_to_search if b != '.']

        for base in bases_to_search:
            pkg_path = os.path.join(base, *parts)

            # Try .el file first
            file_cand = pkg_path + '.el'
            if os.path.isfile(file_cand):
                path_found = file_cand
                base_found = base
                break

            # Try .el package
            init_cand = os.path.join(pkg_path, '__init__.el')
            if os.path.isfile(init_cand):
                path_found = init_cand
                base_found = base
                break

            # Try .py file (for stdlib modules)
            py_file_cand = pkg_path + '.py'
            if os.path.isfile(py_file_cand):
                path_found = py_file_cand
                base_found = base
                is_python_module = True
                break

        if path_found is None:
            # Include the search paths to aid debugging and a hint for adding paths
            searched = '; '.join(os.path.abspath(p) for p in self.module_search_path)
            raise RuntimeErrorEL(
                f"Module '{name}' not found. Searched: {searched}. "
                f"Hint: add a directory with -I or set EL_PATH to include additional module paths."
            )

        # If it's a Python module, load it using FFI
        if is_python_module:
            import importlib.util

            # Use a unique temporary name to avoid conflicts with Python's stdlib
            temp_module_name = f'_el_stdlib_{name.replace(".", "_")}'

            spec = importlib.util.spec_from_file_location(temp_module_name, path_found)
            if spec is None or spec.loader is None:
                raise RuntimeErrorEL(f"Failed to load Python module '{name}' from {path_found}")

            py_module = importlib.util.module_from_spec(spec)
            # Register with temp name to avoid shadowing Python's stdlib
            sys.modules[temp_module_name] = py_module
            spec.loader.exec_module(py_module)

            # Clean up sys.modules
            if temp_module_name in sys.modules:
                del sys.modules[temp_module_name]

            # Convert Python module to EL dict with exported names
            module_dict: dict[str, Any] = _ModuleDict({'__name__': name, '__file__': path_found})

            # Get __all__ if available, otherwise use public names
            if hasattr(py_module, '__all__'):
                export_names = py_module.__all__
            else:
                export_names = [n for n in dir(py_module) if not n.startswith('_')]

            # Import each exported name
            for attr_name in export_names:
                attr = getattr(py_module, attr_name)
                # Wrap Python objects using FFI
                from .ffi import python_to_el
                module_dict[attr_name] = python_to_el(attr)

            # Inject interpreter reference for stdlib modules that need it (e.g. functools)
            if hasattr(py_module, '_interp_ref'):
                py_module._interp_ref = self

            self.module_cache[name] = module_dict
            # Ensure parent packages exist in cache and are linked (e.g.
            # `import os.path` resolving straight to a .py leaf module
            # must still populate/link self.module_cache['os'] - without
            # this, plain `import os.path` crashed with KeyError('os')
            # since nothing had ever registered the parent package).
            if len(parts) > 1 and base_found is not None:
                self._ensure_parent_packages_linked(parts)
                parent_name = '.'.join(parts[:-1])
                if parent_name in self.module_cache:
                    self.module_cache[parent_name][parts[-1]] = module_dict
            return module_dict
        # Ensure parent packages exist in cache and are linked
        if len(parts) > 1 and base_found is not None:
            self._ensure_parent_packages_linked(parts)
        # Pre-register module placeholder so relative imports during init can resolve current module
        module_dict: dict[str, Any] = _ModuleDict({'__name__': name, '__file__': path_found})
        if os.path.basename(path_found) == '__init__.el':
            module_dict['__path__'] = os.path.dirname(path_found)
        self.module_cache[name] = module_dict
        # Link this module into its immediate parent package early
        if len(parts) > 1:
            parent_name = '.'.join(parts[:-1])
            if parent_name in self.module_cache:
                self.module_cache[parent_name][parts[-1]] = module_dict
        with open(path_found, 'r', encoding='utf-8') as f:
            source = f.read()
        from .lexer import Lexer
        from .parser import Parser
        # Attempt AST cache first (unless disabled)
        try:
            from .cli import VERSION as _EL_VER  # reuse CLI version string
        except Exception:
            _EL_VER = "0"
        try:
            from .cache import load_ast_from_cache, write_ast_cache
        except Exception:
            load_ast_from_cache = None  # type: ignore
            write_ast_cache = None  # type: ignore
        src_path = Path(path_found)
        prog = None
        # Check runtime toggle and environment override
        import os as _os
        _disable_env = (_os.getenv('EL_DISABLE_AST_CACHE') or '').strip().lower()
        _env_disabled = _disable_env in ('1', 'true', 'yes', 'on')
        _cache_allowed = (self.enable_ast_cache and not _env_disabled)
        if _cache_allowed and load_ast_from_cache is not None:
            cached = load_ast_from_cache(src_path, _EL_VER)
            if cached is not None:
                prog = cached
        if prog is None:
            toks = Lexer(source).lex()
            prog = Parser(toks).parse()
            # Only write cache when allowed
            if _cache_allowed and write_ast_cache is not None:
                try:
                    write_ast_cache(src_path, _EL_VER, prog)
                except Exception:
                    pass
        # New interpreter instance for module to isolate globals but share cache
        mod_interp = Interpreter()
        mod_interp.module_cache = self.module_cache
        mod_interp.module_search_path = self.module_search_path
        mod_interp.current_file_name = path_found
        # Inside an imported module, __name__ is the module's dotted name.
        mod_interp.globals.define('__name__', name)
        # Builtins are merged into the same global mapping, so record which
        # names the module body actually writes and export only those -
        # otherwise every helper builtin (get/keys/list/...) leaks into the
        # module namespace.
        module_writes: set = set()
        mod_interp.globals.values._writes = module_writes
        mod_interp.exec(prog)
        exports = {
            k: v for k, v in mod_interp.env.values.items()
            if k in module_writes and (not k.startswith('_') or k == '__all__')
        }
        # Update module dict in place to preserve references and metadata
        module_dict.update(exports)
        return module_dict

    # Pattern matching helpers
    def _match_pattern(self, pat: PatternNode, value: Any, env: "Env",
                       bindings: Optional[dict] = None) -> bool:
        """Try to match *pat* against *value*.

        Captures are collected into ``bindings`` rather than written
        into ``env`` immediately: a pattern that fails partway through
        must not leak (or overwrite) any of the variables it bound so
        far - Python only commits the bindings of a case once its
        pattern has fully matched (guard failures do keep them, since
        the pattern itself matched). The caller commits ``bindings``
        with ``Env.assign`` so they follow normal function/global/
        nonlocal scoping instead of landing in a transient loop block
        scope.
        """
        if bindings is None:
            bindings = {}
        if isinstance(pat, WildcardPattern):
            return True
        # ClassPattern: match instances of a class by name and bind attributes by position
        from .ast_nodes import ClassPattern as _ClassPattern  # local import to avoid circulars
        if isinstance(pat, _ClassPattern):
            from .interpreter import ELInstance as _ELI
            if not isinstance(value, _ELI):
                # Builtin-type class patterns (e.g. `case int():`,
                # `case str() as s:`) match plain Python values by type,
                # like Python's own match statement - but (as in Python)
                # only support the bare type-check form, not positional
                # attribute extraction, since builtins have no
                # __match_args__ here.
                _BUILTIN_PATTERN_TYPES = {
                    'int': int, 'float': float, 'str': str, 'bool': bool,
                    'list': list, 'dict': dict, 'tuple': tuple, 'set': set,
                    'frozenset': frozenset, 'bytes': bytes, 'bytearray': bytearray,
                    'complex': complex,
                }
                py_type = _BUILTIN_PATTERN_TYPES.get(pat.name)
                if py_type is None or pat.args or pat.kwargs:
                    return False
                # bool is a subclass of int in Python; only match bool
                # patterns against actual bools, and int patterns against
                # non-bool ints (mirroring isinstance(True, int) being
                # True but kept separate for pattern matching intent).
                if py_type is int and isinstance(value, bool):
                    return False
                return isinstance(value, py_type)
            # match by class name (including inheritance)
            cur = value.cls
            matches = False
            while cur is not None:
                if cur.name == pat.name:
                    matches = True
                    break
                cur = cur.base
            if not matches:
                return False
            # First, match and bind keyword attributes by name exactly
            for key, subpat in getattr(pat, 'kwargs', []) or []:
                try:
                    val = value.get_attr(key)
                except RuntimeErrorEL:
                    return False
                if not self._match_pattern(subpat, val, env, bindings):
                    return False
            # Bind positional attributes in order, per __match_args__ if
            # the class defines it (Python's own mechanism for mapping
            # position -> attribute name in a class pattern), falling
            # back to the x/y/z/arg{idx} heuristic only when it doesn't.
            if pat.args:
                match_args = None
                try:
                    raw = value.get_attr('__match_args__', _type_only=True)
                    if isinstance(raw, (list, tuple)):
                        match_args = list(raw)
                except RuntimeErrorEL:
                    match_args = None
                if match_args is not None and len(pat.args) > len(match_args):
                    return False
                for idx, subpat in enumerate(pat.args):
                    if match_args is not None:
                        candidates = [match_args[idx]]
                    else:
                        # Common Pythonic convention: x, y, z for 2D/3D points, else "arg{idx}"
                        if idx == 0:
                            candidates = ['x', 'arg0']
                        elif idx == 1:
                            candidates = ['y', 'arg1']
                        elif idx == 2:
                            candidates = ['z', 'arg2']
                        else:
                            candidates = [f'arg{idx}']
                    found = False
                    for name in candidates:
                        try:
                            val = value.get_attr(name)
                            if self._match_pattern(subpat, val, env, bindings):
                                found = True
                                break
                        except RuntimeErrorEL:
                            continue
                    if not found:
                        return False
            return True
        if isinstance(pat, OrPattern):
            for opt in pat.options:
                # stage each alternative's captures separately so a
                # failed one leaks nothing into the outer bindings
                opt_bindings = {}
                if self._match_pattern(opt, value, env, opt_bindings):
                    bindings.update(opt_bindings)
                    return True
            return False
        if isinstance(pat, LiteralPattern):
            # PEP 634: True/False/None literal patterns compare by identity
            # (so `case true:` must not match 1); other literals use ==.
            if pat.value is None or isinstance(pat.value, bool):
                return value is pat.value
            return value == pat.value
        from .ast_nodes import AsPattern as _AsPattern
        if isinstance(pat, _AsPattern):
            if not self._match_pattern(pat.pattern, value, env, bindings):
                return False
            bindings[pat.name] = value
            return True
        from .ast_nodes import ValuePattern as _ValuePattern
        if isinstance(pat, _ValuePattern):
            # A dotted-name value pattern (`case Status.PENDING:`):
            # evaluate the dotted expression at match time in the
            # *current* env (so `Status` resolves normally), not the
            # pattern-binding env, and compare by equality.
            return value == self.eval_expr(pat.expr)
        if isinstance(pat, VarPattern):
            bindings[pat.name] = value
            return True
        if isinstance(pat, TuplePattern):
            if not isinstance(value, (list, tuple)):
                return False
            # support a single StarRestPattern capturing middle elements
            star_indices = [i for i,e in enumerate(pat.elements) if isinstance(e, StarRestPattern)]
            if star_indices:
                if len(star_indices) > 1:
                    return False
                idx = star_indices[0]
                pre = pat.elements[:idx]
                post = pat.elements[idx+1:]
                if len(value) < len(pre)+len(post):
                    return False
                # bind pre
                for p2, v2 in zip(pre, value[:len(pre)]):
                    if not self._match_pattern(p2, v2, env, bindings):
                        return False
                rest_count = len(value) - len(pre) - len(post)
                rest_node = pat.elements[idx]
                if isinstance(rest_node, StarRestPattern):
                    bindings[rest_node.name] = list(value[len(pre):len(pre)+rest_count])
                else:
                    return False
                tail_vals = value[len(pre)+rest_count:]
                for p2, v2 in zip(post, tail_vals):
                    if not self._match_pattern(p2, v2, env, bindings):
                        return False
                return True
            else:
                if len(pat.elements) != len(value):
                    return False
                for p2, v2 in zip(pat.elements, value):
                    if not self._match_pattern(p2, v2, env, bindings):
                        return False
                return True
        if isinstance(pat, DictPattern):
            if not isinstance(value, dict):
                return False
            matched_keys = []
            for raw_key, p in pat.entries:
                key = self.eval_expr(raw_key) if isinstance(raw_key, Expr) else raw_key
                if key not in value:
                    return False
                if not self._match_pattern(p, value[key], env, bindings):
                    return False
                matched_keys.append(key)
            rest_name = getattr(pat, 'rest', None)
            if rest_name is not None:
                bindings[rest_name] = {k: v for k, v in value.items() if k not in matched_keys}
            return True
        return False
