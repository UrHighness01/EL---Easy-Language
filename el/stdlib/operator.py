"""
EL Operator Standard Library Module

Function equivalents of Python's operators, backed by Python's operator
module. Useful as callbacks for functions like sorted(key=...),
functools.reduce, map, etc.
"""

import operator as _operator_module


def _is_el_instance(obj):
    return type(obj).__name__ == 'ELInstance'


def _raw_to_python(value):
    # Like the generic FFI boundary's el_to_python, but leaves an
    # ELInstance alone instead of flattening it to a plain dict of its
    # fields - needed by the container-protocol ops below (contains/
    # getitem/setitem/delitem/countOf/indexOf) so a custom __contains__/
    # __getitem__/etc. can still be reached via ELInstance's own native
    # dunder bridges, which only work on the real object, not a lossy
    # dict copy of its fields.
    if _is_el_instance(value):
        return value
    from el.ffi import el_to_python
    return el_to_python(value)


def _el_binary_dunder(interp, a, b, dunder, rdunder, real_func, idunder=None):
    # Like _el_unary_dunder below, but for binary operators: an
    # ELInstance crosses the FFI boundary as itself (not auto-
    # converted), so operator.add/sub/mul/etc previously either saw a
    # flattened dict (crashing on the real operator module) or the
    # bare ELInstance (same crash) instead of calling its __add__/
    # __radd__/__iadd__. Tries idunder (for an in-place op like
    # operator.iadd) first, then dunder on `a`, then rdunder on `b` if
    # `a` doesn't handle it - matching Python's own binary-operator
    # dispatch protocol.
    from el.interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
    if isinstance(a, _ELInst):
        if idunder is not None:
            r = interp._try_dunder(a, idunder, [b])
            if r is not _DUNDER_MISSING and r is not NotImplemented:
                return r
        r = interp._try_dunder(a, dunder, [b])
        if r is not _DUNDER_MISSING and r is not NotImplemented:
            return r
    if isinstance(b, _ELInst):
        r = interp._try_dunder(b, rdunder, [a])
        if r is not _DUNDER_MISSING and r is not NotImplemented:
            return r
    return real_func(_raw_to_python(a), _raw_to_python(b))


def add(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__add__', '__radd__', _operator_module.add)


add._el_raw_args = True


def sub(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__sub__', '__rsub__', _operator_module.sub)


sub._el_raw_args = True


def mul(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__mul__', '__rmul__', _operator_module.mul)


mul._el_raw_args = True


def truediv(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__truediv__', '__rtruediv__', _operator_module.truediv)


truediv._el_raw_args = True


def floordiv(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__floordiv__', '__rfloordiv__', _operator_module.floordiv)


floordiv._el_raw_args = True


def mod(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__mod__', '__rmod__', _operator_module.mod)


mod._el_raw_args = True


def pow(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__pow__', '__rpow__', _operator_module.pow)


pow._el_raw_args = True


def _el_unary_dunder(interp, a, dunder, real_func):
    # Unlike __contains__/__bool__/__iter__, ELInstance has no native
    # Python-level bridge for __pos__/__neg__/__invert__/__index__ -
    # real Python's operator.pos/neg/invert/index only ever see a
    # genuine Python object's own dunder, so an ELInstance needs its
    # own dispatch here rather than delegating straight to the real
    # operator module (which previously saw either a flattened dict,
    # crashing with "bad operand type for unary -: 'dict'", or the
    # bare ELInstance, crashing the same way with 'ELInstance').
    from el.interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
    if isinstance(a, _ELInst):
        r = interp._try_dunder(a, dunder, [])
        if r is not _DUNDER_MISSING:
            return r
    return real_func(_raw_to_python(a))


def neg(interp, a):
    return _el_unary_dunder(interp, a, '__neg__', _operator_module.neg)


neg._el_raw_args = True


def pos(interp, a):
    return _el_unary_dunder(interp, a, '__pos__', _operator_module.pos)


pos._el_raw_args = True


def abs(a):
    return _operator_module.abs(a)


def eq(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__eq__', '__eq__', _operator_module.eq)


eq._el_raw_args = True


def ne(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__ne__', '__ne__', _operator_module.ne)


ne._el_raw_args = True


def lt(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__lt__', '__gt__', _operator_module.lt)


lt._el_raw_args = True


def le(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__le__', '__ge__', _operator_module.le)


le._el_raw_args = True


def gt(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__gt__', '__lt__', _operator_module.gt)


gt._el_raw_args = True


def ge(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__ge__', '__le__', _operator_module.ge)


ge._el_raw_args = True


def and_(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__and__', '__rand__', _operator_module.and_)


and_._el_raw_args = True


def or_(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__or__', '__ror__', _operator_module.or_)


or_._el_raw_args = True


def xor(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__xor__', '__rxor__', _operator_module.xor)


xor._el_raw_args = True


def not_(a):
    return _operator_module.not_(a)


def truth(interp, a):
    return _operator_module.truth(_raw_to_python(a))


truth._el_raw_args = True


def is_(a, b):
    return _operator_module.is_(a, b)


def is_not(a, b):
    return _operator_module.is_not(a, b)


def countOf(interp, a, b):
    return _operator_module.countOf(_raw_to_python(a), _raw_to_python(b))


countOf._el_raw_args = True


def indexOf(interp, a, b):
    return _operator_module.indexOf(_raw_to_python(a), _raw_to_python(b))


indexOf._el_raw_args = True


def contains(interp, a, b):
    return _operator_module.contains(_raw_to_python(a), _raw_to_python(b))


contains._el_raw_args = True


def getitem(interp, obj, key):
    return _operator_module.getitem(_raw_to_python(obj), _raw_to_python(key))


getitem._el_raw_args = True


def setitem(interp, obj, key, value):
    return _operator_module.setitem(_raw_to_python(obj), _raw_to_python(key), _raw_to_python(value))


setitem._el_raw_args = True


def delitem(interp, obj, key):
    return _operator_module.delitem(_raw_to_python(obj), _raw_to_python(key))


delitem._el_raw_args = True


def concat(a, b):
    return _operator_module.concat(a, b)


class _ELItemGetter:
    """itemgetter() that keeps the real tuple type for multiple items
    and supports ELInstance objects with a custom __getitem__ (via
    _raw_to_python, like getitem() above). Delegating straight to
    Python's own operator.itemgetter and letting the generic FFI
    call boundary convert its result meant python_to_el() flattened
    the real tuple itemgetter(1, 3)(seq) returns into an EL list,
    losing tuple identity (unlike real Python)."""
    _el_raw_args = True

    def __init__(self, *items):
        self.items = items

    def __call__(self, interp, obj):
        from el.ffi import python_to_el
        raw_obj = _raw_to_python(obj)
        if len(self.items) == 1:
            return python_to_el(_operator_module.getitem(raw_obj, _raw_to_python(self.items[0])))
        return tuple(
            python_to_el(_operator_module.getitem(raw_obj, _raw_to_python(i)))
            for i in self.items
        )

    def __repr__(self):
        return f"operator.itemgetter({', '.join(repr(i) for i in self.items)})"


def itemgetter(*items):
    return _ELItemGetter(*items)


def _el_getattr_one(obj, dotted_name):
    """Resolve a (possibly dotted) attribute path against obj, which may
    be an ELInstance (whose attributes live in .fields, not real Python
    attributes), a module/plain dict, or a genuine Python object."""
    from el.interpreter import ELInstance
    for part in dotted_name.split('.'):
        if isinstance(obj, ELInstance):
            try:
                obj = obj.get_attr(part)
            except Exception as e:
                raise AttributeError(str(e)) from e
        elif isinstance(obj, dict):
            if part not in obj:
                raise AttributeError(part)
            obj = obj[part]
        else:
            obj = getattr(obj, part)
    return obj


class _ELAttrGetter:
    """attrgetter() that works on ELInstance objects, not just real Python
    ones. Python's own operator.attrgetter can't be used directly: by the
    time its getter is called, python_to_el/el_to_python would already
    have flattened an ELInstance argument into a plain dict of fields,
    losing attribute access (`dict` has no attribute 'x'). Tagging this
    with _el_raw_args makes the FFI boundary hand it the EL value as-is.
    """
    _el_raw_args = True

    def __init__(self, *attrs):
        self.attrs = attrs

    def __call__(self, interp, obj):
        if len(self.attrs) == 1:
            return _el_getattr_one(obj, self.attrs[0])
        return tuple(_el_getattr_one(obj, a) for a in self.attrs)

    def __repr__(self):
        return f"operator.attrgetter({', '.join(repr(a) for a in self.attrs)})"


def attrgetter(*attrs):
    return _ELAttrGetter(*attrs)


class _ELMethodCaller:
    """methodcaller() that dispatches through EL's own calling convention
    for EL-native methods (Function/bound-method objects take (interp,
    args), not Python's plain fn(*args))."""
    _el_raw_args = True

    def __init__(self, name, *args, **kwargs):
        self.name = name
        self.args = args
        self.kwargs = kwargs

    def __call__(self, interp, obj):
        method = _el_getattr_one(obj, self.name)
        type_name = type(method).__name__
        if type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod'):
            if self.kwargs:
                method._pending_kw_values = dict(self.kwargs)
            try:
                return method(interp, list(self.args))
            except TypeError:
                return method(interp, list(self.args), dict(self.kwargs))
        return method(*self.args, **self.kwargs)

    def __repr__(self):
        return f"operator.methodcaller({self.name!r})"


def index(interp, a):
    from el.interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
    if isinstance(a, _ELInst):
        r = interp._try_dunder(a, '__index__', [])
        if r is not _DUNDER_MISSING:
            from el.interpreter import _check_index_result
            return _check_index_result(r)
    return _operator_module.index(_raw_to_python(a))


index._el_raw_args = True


def length_hint(interp, obj, default=0):
    # obj may be an EL class instance defining __length_hint__ - real
    # Python's operator.length_hint() only ever sees len()/
    # __length_hint__ on a genuine Python object, so an ELInstance
    # (which crosses the FFI boundary as itself, not auto-converted)
    # needs its own dunder dispatch here rather than delegating
    # straight to the real operator module, which has no idea how to
    # call an EL method.
    from el.interpreter import ELInstance as _ELInst, _MISSING as _DUNDER_MISSING
    if isinstance(obj, _ELInst):
        # Match CPython's PyObject_LengthHint order: try __len__ first,
        # falling back to __length_hint__ when __len__ is absent or
        # raises/returns a non-int (a TypeError from len()). A negative
        # __len__ result still raises ValueError. The __length_hint__
        # result itself must be a non-negative int, like CPython.
        try:
            r = interp._try_dunder(obj, '__len__', [])
        except TypeError:
            r = _DUNDER_MISSING
        if r is not _DUNDER_MISSING and isinstance(r, int) and not isinstance(r, bool):
            if r < 0:
                raise ValueError("__len__() should return >= 0")
            return r
        r = interp._try_dunder(obj, '__length_hint__', [])
        if r is not _DUNDER_MISSING:
            if not isinstance(r, int):
                from el.interpreter import _display_type_name as _dtn
                raise TypeError(f"__length_hint__ must be an integer, not {_dtn(r)}")
            if r < 0:
                raise ValueError("__length_hint__() should return >= 0")
            return r
        return default
    return _operator_module.length_hint(obj, default)


length_hint._el_raw_args = True


def iadd(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__add__', '__radd__', _operator_module.iadd, idunder='__iadd__')


iadd._el_raw_args = True


def isub(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__sub__', '__rsub__', _operator_module.isub, idunder='__isub__')


isub._el_raw_args = True


def imul(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__mul__', '__rmul__', _operator_module.imul, idunder='__imul__')


imul._el_raw_args = True


def itruediv(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__truediv__', '__rtruediv__', _operator_module.itruediv, idunder='__itruediv__')


itruediv._el_raw_args = True


def ifloordiv(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__floordiv__', '__rfloordiv__', _operator_module.ifloordiv, idunder='__ifloordiv__')


ifloordiv._el_raw_args = True


def imod(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__mod__', '__rmod__', _operator_module.imod, idunder='__imod__')


imod._el_raw_args = True


def ipow(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__pow__', '__rpow__', _operator_module.ipow, idunder='__ipow__')


ipow._el_raw_args = True


def iand(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__and__', '__rand__', _operator_module.iand, idunder='__iand__')


iand._el_raw_args = True


def ior(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__or__', '__ror__', _operator_module.ior, idunder='__ior__')


ior._el_raw_args = True


def ixor(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__xor__', '__rxor__', _operator_module.ixor, idunder='__ixor__')


ixor._el_raw_args = True


def iconcat(a, b):
    return _operator_module.iconcat(a, b)


def methodcaller(name, *args, **kwargs):
    return _ELMethodCaller(name, *args, **kwargs)


def lshift(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__lshift__', '__rlshift__', _operator_module.lshift)


lshift._el_raw_args = True


def rshift(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__rshift__', '__rrshift__', _operator_module.rshift)


rshift._el_raw_args = True


def ilshift(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__lshift__', '__rlshift__', _operator_module.ilshift, idunder='__ilshift__')


ilshift._el_raw_args = True


def irshift(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__rshift__', '__rrshift__', _operator_module.irshift, idunder='__irshift__')


irshift._el_raw_args = True


def matmul(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__matmul__', '__rmatmul__', _operator_module.matmul)


matmul._el_raw_args = True


def imatmul(interp, a, b):
    return _el_binary_dunder(interp, a, b, '__matmul__', '__rmatmul__', _operator_module.imatmul, idunder='__imatmul__')


imatmul._el_raw_args = True


def invert(interp, a):
    return _el_unary_dunder(interp, a, '__invert__', _operator_module.invert)


invert._el_raw_args = True


def inv(interp, a):
    return _el_unary_dunder(interp, a, '__invert__', _operator_module.inv)


inv._el_raw_args = True


def call(interp, obj, *args, **kwargs):
    # Tagged _el_raw_args (so `obj` keeps its EL identity) since an EL
    # Function needs EL's (interp, args) calling convention rather than a
    # plain Python call. operator.call itself was added in Python 3.11 -
    # the EL-level wrapper is a thin reimplementation so it works on
    # older runtimes too.
    type_name = type(obj).__name__
    if type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                      'BuiltinFunction', 'PythonFunction', 'PythonMethod'):
        if kwargs:
            obj._pending_kw_values = dict(kwargs)
        try:
            return obj(interp, list(args))
        except TypeError:
            return obj(interp, list(args), dict(kwargs))
    return obj(*args, **kwargs)


call._el_raw_args = True


def is_none(a):
    return a is None


def is_not_none(a):
    return a is not None


__all__ = [
    'add', 'sub', 'mul', 'truediv', 'floordiv', 'mod', 'pow', 'neg', 'pos', 'abs',
    'eq', 'ne', 'lt', 'le', 'gt', 'ge',
    'and_', 'or_', 'xor', 'not_', 'truth',
    'is_', 'is_not', 'contains', 'countOf', 'indexOf',
    'getitem', 'setitem', 'delitem', 'concat',
    'itemgetter', 'attrgetter', 'methodcaller',
    'index', 'length_hint',
    'iadd', 'isub', 'imul', 'itruediv', 'ifloordiv', 'imod', 'ipow',
    'iand', 'ior', 'ixor', 'iconcat',
    'lshift', 'rshift', 'ilshift', 'irshift', 'matmul', 'imatmul',
    'invert', 'inv', 'call', 'is_none', 'is_not_none',
]
