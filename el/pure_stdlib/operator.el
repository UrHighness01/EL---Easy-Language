# Pure EL operator - drop-in replacement for Python's operator module.
# Function equivalents of EL's own operators, useful as callbacks for
# sorted(key=...), reduce, map, etc. EL's native operators already
# dispatch dunders on class instances, so these simply delegate to them.
#
# Capture the global abs builtin before this module's own abs() shadows
# it in this scope (module scope == the chain it'd otherwise be looked
# up through), to avoid infinite self-recursion.
_builtin_abs = abs

def add(a, b):
    return a + b

def sub(a, b):
    return a - b

def mul(a, b):
    return a * b

def truediv(a, b):
    return a / b

def floordiv(a, b):
    return a // b

def mod(a, b):
    return a % b

def pow(a, b):
    return a ** b

def neg(a):
    return -a

def pos(a):
    return +a

def abs(a):
    return _builtin_abs(a)

def eq(a, b):
    return a == b

def ne(a, b):
    return a != b

def lt(a, b):
    return a < b

def le(a, b):
    return a <= b

def gt(a, b):
    return a > b

def ge(a, b):
    return a >= b

def and_(a, b):
    return a & b

def or_(a, b):
    return a | b

def xor(a, b):
    return a ^ b

def not_(a):
    return not a

def truth(a):
    return bool(a)

def is_(a, b):
    return a is b

def is_not(a, b):
    return not (a is b)

def countOf(a, b):
    count = 0
    for item in a:
        if item == b:
            count = count + 1
    return count

def indexOf(a, b):
    i = 0
    for item in a:
        if item == b:
            return i
        i = i + 1
    raise ValueError("sequence.index(x): x not in sequence")

def contains(a, b):
    return b in a

def getitem(obj, key):
    return obj[key]

def setitem(obj, key, value):
    obj[key] = value

def delitem(obj, key):
    del obj[key]

def concat(a, b):
    return a + b

def index(a):
    # Like Python's operator.index: only objects implementing __index__
    # are accepted (plain ints/bools and EL classes defining it); other
    # types raise TypeError rather than being coerced with int(). The
    # __index__ result itself must be a real int, mirroring CPython's
    # PyNumber_Index validation (a str/float/bool return is not
    # silently coerced).
    if hasattr(a, "__index__"):
        r = a.__index__()
        if not isinstance(r, int) or isinstance(r, bool):
            raise TypeError("__index__ returned non-int")
        return r
    raise TypeError("'" + type(a) + "' object cannot be interpreted as an integer")

def length_hint(obj, default=0):
    # Mirrors CPython's PyObject_LengthHint: try len() first (a TypeError
    # from __len__, e.g. a non-int return value, falls back to
    # __length_hint__/default just like CPython), and validate that a
    # __length_hint__ result is a non-negative int instead of returning
    # the raw value.
    if hasattr(obj, "__len__"):
        try:
            return len(obj)
        except TypeError:
            pass
    if hasattr(obj, "__length_hint__"):
        hint = obj.__length_hint__()
        if not isinstance(hint, int):
            raise TypeError("__length_hint__ must be an integer, not " + type(hint))
        if hint < 0:
            raise ValueError("__length_hint__() should return >= 0")
        return hint
    return default

# In-place operators: real Python's operator.iadd/etc. call __iadd__
# directly when present (distinct from plain __add__, since x += y on
# a mutable object - like list.__iadd__ - mutates in place rather than
# constructing a new value), falling back to the plain operator
# otherwise (e.g. a plain int, which has no __iadd__ of its own).
def iadd(a, b):
    return a.__iadd__(b) if hasattr(a, "__iadd__") else a + b

def isub(a, b):
    return a.__isub__(b) if hasattr(a, "__isub__") else a - b

def imul(a, b):
    return a.__imul__(b) if hasattr(a, "__imul__") else a * b

def itruediv(a, b):
    return a.__itruediv__(b) if hasattr(a, "__itruediv__") else a / b

def ifloordiv(a, b):
    return a.__ifloordiv__(b) if hasattr(a, "__ifloordiv__") else a // b

def imod(a, b):
    return a.__imod__(b) if hasattr(a, "__imod__") else a % b

def ipow(a, b):
    return a.__ipow__(b) if hasattr(a, "__ipow__") else a ** b

def iand(a, b):
    return a.__iand__(b) if hasattr(a, "__iand__") else a & b

def ior(a, b):
    return a.__ior__(b) if hasattr(a, "__ior__") else a | b

def ixor(a, b):
    return a.__ixor__(b) if hasattr(a, "__ixor__") else a ^ b

def iconcat(a, b):
    # Real operator.iconcat performs a += b, so a mutable sequence (list)
    # is modified in place and returned, rather than producing a new one.
    return a.__iadd__(b) if hasattr(a, "__iadd__") else a + b

def itemgetter(*items):
    if len(items) == 1:
        i = items[0]
        return lambda obj: obj[i]
    return lambda obj: tuple([obj[i] for i in items])

def _getattr_dotted(obj, dotted_name):
    # attrgetter supports dotted paths ("a.b.c"), unlike plain getattr().
    for part in dotted_name.split("."):
        obj = getattr(obj, part)
    return obj

def attrgetter(*attrs):
    if len(attrs) == 1:
        name = attrs[0]
        return lambda obj: _getattr_dotted(obj, name)
    return lambda obj: tuple([_getattr_dotted(obj, name) for name in attrs])

def methodcaller(name, *args, **kwargs):
    def caller(obj):
        method = getattr(obj, name)
        return method(*args, **kwargs)
    return caller

def lshift(a, b):
    return a << b

def rshift(a, b):
    return a >> b

def ilshift(a, b):
    return a.__ilshift__(b) if hasattr(a, "__ilshift__") else a << b

def irshift(a, b):
    return a.__irshift__(b) if hasattr(a, "__irshift__") else a >> b

def matmul(a, b):
    return a @ b

def imatmul(a, b):
    return a.__imatmul__(b) if hasattr(a, "__imatmul__") else a @ b

def invert(a):
    return ~a

def inv(a):
    return ~a

def call(obj, *args, **kwargs):
    return obj(*args, **kwargs)

def is_none(a):
    return a is null

def is_not_none(a):
    return a is not null

__all__ = ['add', 'sub', 'mul', 'truediv', 'floordiv', 'mod', 'pow', 'neg', 'pos', 'abs', 'eq', 'ne', 'lt', 'le', 'gt', 'ge', 'and_', 'or_', 'xor', 'not_', 'truth', 'is_', 'is_not', 'contains', 'countOf', 'indexOf', 'getitem', 'setitem', 'delitem', 'concat', 'itemgetter', 'attrgetter', 'methodcaller', 'index', 'length_hint', 'iadd', 'isub', 'imul', 'itruediv', 'ifloordiv', 'imod', 'ipow', 'iand', 'ior', 'ixor', 'iconcat', 'lshift', 'rshift', 'ilshift', 'irshift', 'matmul', 'imatmul', 'invert', 'inv', 'call', 'is_none', 'is_not_none']
