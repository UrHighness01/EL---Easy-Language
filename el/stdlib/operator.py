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


def add(a, b):
    return _operator_module.add(a, b)


def sub(a, b):
    return _operator_module.sub(a, b)


def mul(a, b):
    return _operator_module.mul(a, b)


def truediv(a, b):
    return _operator_module.truediv(a, b)


def floordiv(a, b):
    return _operator_module.floordiv(a, b)


def mod(a, b):
    return _operator_module.mod(a, b)


def pow(a, b):
    return _operator_module.pow(a, b)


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


def eq(a, b):
    return _operator_module.eq(a, b)


def ne(a, b):
    return _operator_module.ne(a, b)


def lt(a, b):
    return _operator_module.lt(a, b)


def le(a, b):
    return _operator_module.le(a, b)


def gt(a, b):
    return _operator_module.gt(a, b)


def ge(a, b):
    return _operator_module.ge(a, b)


def and_(a, b):
    return _operator_module.and_(a, b)


def or_(a, b):
    return _operator_module.or_(a, b)


def xor(a, b):
    return _operator_module.xor(a, b)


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


def itemgetter(*items):
    return _operator_module.itemgetter(*items)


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
    return _el_unary_dunder(interp, a, '__index__', _operator_module.index)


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
        r = interp._try_dunder(obj, '__length_hint__', [])
        if r is not _DUNDER_MISSING:
            return r
        r = interp._try_dunder(obj, '__len__', [])
        if r is not _DUNDER_MISSING:
            return r
        return default
    return _operator_module.length_hint(obj, default)


length_hint._el_raw_args = True


def iadd(a, b):
    return _operator_module.iadd(a, b)


def isub(a, b):
    return _operator_module.isub(a, b)


def imul(a, b):
    return _operator_module.imul(a, b)


def itruediv(a, b):
    return _operator_module.itruediv(a, b)


def ifloordiv(a, b):
    return _operator_module.ifloordiv(a, b)


def imod(a, b):
    return _operator_module.imod(a, b)


def ipow(a, b):
    return _operator_module.ipow(a, b)


def iand(a, b):
    return _operator_module.iand(a, b)


def ior(a, b):
    return _operator_module.ior(a, b)


def ixor(a, b):
    return _operator_module.ixor(a, b)


def iconcat(a, b):
    return _operator_module.iconcat(a, b)


def methodcaller(name, *args, **kwargs):
    return _ELMethodCaller(name, *args, **kwargs)


def lshift(a, b):
    return _operator_module.lshift(a, b)


def rshift(a, b):
    return _operator_module.rshift(a, b)


def ilshift(a, b):
    return _operator_module.ilshift(a, b)


def irshift(a, b):
    return _operator_module.irshift(a, b)


def matmul(a, b):
    return _operator_module.matmul(a, b)


def imatmul(a, b):
    return _operator_module.imatmul(a, b)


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
