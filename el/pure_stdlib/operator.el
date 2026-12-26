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
    return a.__index__() if hasattr(a, "__index__") else int(a)

def length_hint(obj, default=0):
    if hasattr(obj, "__len__"):
        return len(obj)
    if hasattr(obj, "__length_hint__"):
        return obj.__length_hint__()
    return default

# In-place operators: EL's augmented-assignment dispatch (x += y) is
# what actually implements __iadd__/etc. on class instances, so these
# simply apply the plain operator and return the result - the common
# fallback real Python's own operator.iadd/etc. use when a type has no
# __iadd__ of its own (e.g. a plain int), and adequate here since EL
# calls these as plain functions rather than through `+=` itself.
def iadd(a, b):
    return a + b

def isub(a, b):
    return a - b

def imul(a, b):
    return a * b

def itruediv(a, b):
    return a / b

def ifloordiv(a, b):
    return a // b

def imod(a, b):
    return a % b

def ipow(a, b):
    return a ** b

def iand(a, b):
    return a & b

def ior(a, b):
    return a | b

def ixor(a, b):
    return a ^ b

def iconcat(a, b):
    return a + b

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
    return a << b

def irshift(a, b):
    return a >> b

def matmul(a, b):
    return a @ b

def imatmul(a, b):
    return a @ b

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
