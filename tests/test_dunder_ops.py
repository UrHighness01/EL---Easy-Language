"""Tests for __dunder__ operator dispatch on EL class instances."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def run_expr(expr: str):
    return run(f"__result__ = {expr}")["__result__"]


# ── __add__ ──────────────────────────────────────────────────────────────────

def test_dunder_add():
    env = run("""
class Vec:
    def __init__(x, y):
        self.x = x
        self.y = y
    def __add__(other):
        return Vec(self.x + other.x, self.y + other.y)

a = Vec(1, 2)
b = Vec(3, 4)
c = a + b
""")
    c = env["c"]
    assert c.fields["x"] == 4
    assert c.fields["y"] == 6


def test_dunder_sub():
    env = run("""
class Vec:
    def __init__(x, y):
        self.x = x
        self.y = y
    def __sub__(other):
        return Vec(self.x - other.x, self.y - other.y)

a = Vec(5, 3)
b = Vec(2, 1)
c = a - b
""")
    c = env["c"]
    assert c.fields["x"] == 3
    assert c.fields["y"] == 2


def test_dunder_mul():
    env = run("""
class Scalar:
    def __init__(v):
        self.v = v
    def __mul__(other):
        return Scalar(self.v * other.v)

a = Scalar(3)
b = Scalar(4)
c = a * b
""")
    assert env["c"].fields["v"] == 12


# ── __eq__ / __ne__ ──────────────────────────────────────────────────────────

def test_dunder_eq():
    env = run("""
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y
    def __eq__(other):
        return self.x == other.x and self.y == other.y

a = Point(1, 2)
b = Point(1, 2)
c = Point(1, 3)
eq = a == b
ne = a == c
""")
    assert env["eq"] is True
    assert env["ne"] is False


def test_dunder_ne():
    env = run("""
class Token:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v

a = Token('x')
b = Token('y')
result = a != b
""")
    # __ne__ falls back to not __eq__ when __ne__ not defined
    assert env["result"] is True


def test_dunder_eq_reflected_against_non_instance_left_operand():
    """`5 == instance` previously fell back to identity comparison
    (always False) instead of trying the instance's own __eq__ with the
    raw int, because ELInstance.__eq__ only dispatched to the EL-level
    __eq__ dunder when `other` was itself another ELInstance - but
    Python's own int.__eq__(5, instance) returning NotImplemented is
    supposed to make Python retry via instance.__eq__(5), which must
    reach the user's __eq__ even though its argument isn't an
    ELInstance.
    """
    env = run("""
class AlwaysTrue:
    def __eq__(other):
        return true

a = AlwaysTrue()
left_first = (a == 5)
right_first = (5 == a)
""")
    assert env["left_first"] is True
    assert env["right_first"] is True


def test_reflected_ordering_dispatches_when_left_operand_has_no_dunder_at_all():
    """`10 < box` previously raised "'<' not supported between instances
    of 'int' and 'ELInstance'" instead of falling back to box.__gt__(10)
    - the reflected-dispatch branch only triggered when the left
    operand's own dunder returned NotImplemented, not when it was
    altogether missing (r is _MISSING, e.g. a plain int has no EL-level
    dunder to call at all).
    """
    env = run("""
class Box:
    def __init__(v):
        self.v = v
    def __gt__(other):
        return self.v > other

b = Box(5)
result = (10 < b)
"""
    )
    assert env["result"] is False


# ── __lt__ / __le__ / __gt__ / __ge__ ────────────────────────────────────────

def test_dunder_lt():
    env = run("""
class Num:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v

a = Num(2)
b = Num(5)
result = a < b
""")
    assert env["result"] is True


def test_dunder_gt():
    env = run("""
class Num:
    def __init__(v):
        self.v = v
    def __gt__(other):
        return self.v > other.v

a = Num(10)
b = Num(3)
result = a > b
""")
    assert env["result"] is True


def test_dunder_le():
    env = run("""
class Num:
    def __init__(v):
        self.v = v
    def __le__(other):
        return self.v <= other.v

a = Num(3)
b = Num(3)
result = a <= b
""")
    assert env["result"] is True


def test_dunder_ge():
    env = run("""
class Num:
    def __init__(v):
        self.v = v
    def __ge__(other):
        return self.v >= other.v

a = Num(5)
b = Num(3)
result = a >= b
""")
    assert env["result"] is True


# ── __len__ ───────────────────────────────────────────────────────────────────

def test_dunder_len():
    env = run("""
class Bag:
    def __init__(items):
        self.items = items
    def __len__():
        return len(self.items)

b = Bag([1, 2, 3])
result = len(b)
""")
    assert env["result"] == 3


def test_dunder_len_negative_raises_value_error():
    with pytest.raises(Exception) as exc_info:
        run("""
class Weird:
    def __len__():
        return -1

len(Weird())
""")
    assert "0" in str(exc_info.value) or "negative" in str(exc_info.value).lower() or "len" in str(exc_info.value).lower()


def test_dunder_len_bool():
    """__len__ influences truthiness via len()."""
    env = run("""
class Bag:
    def __init__(items):
        self.items = items
    def __len__():
        return len(self.items)

empty = Bag([])
full = Bag([1])
a = len(empty)
b = len(full)
""")
    assert env["a"] == 0
    assert env["b"] == 1


# ── __contains__ ─────────────────────────────────────────────────────────────

def test_dunder_contains():
    env = run("""
class WordSet:
    def __init__(words):
        self.words = words
    def __contains__(item):
        return item in self.words

ws = WordSet(['hello', 'world'])
a = 'hello' in ws
b = 'foo' in ws
""")
    assert env["a"] is True
    assert env["b"] is False


# ── __str__ ──────────────────────────────────────────────────────────────────

def test_dunder_str():
    """str() dispatches __str__ on EL instances."""
    env = run("""
class Color:
    def __init__(name):
        self.name = name
    def __str__():
        return 'Color(' + self.name + ')'

c = Color('red')
result = str(c)
""")
    assert env["result"] == "Color(red)"


# ── fallback (no dunder defined) ─────────────────────────────────────────────

def test_no_dunder_add_raises():
    """Adding instances without __add__ raises TypeError."""
    env = run("""
class Bare:
    def __init__():
        pass
caught = false
try:
    a = Bare()
    b = Bare()
    c = a + b
except TypeError:
    caught = true
""")
    assert env["caught"] is True


# ── __getitem__ / __setitem__ ────────────────────────────────────────────────

def test_getitem_dunder():
    """__getitem__ dispatches for a[i] on a custom class."""
    env = run("""
class Doubler:
    def __getitem__(i):
        return i * 2

d = Doubler()
result = d[3]
""")
    assert env["result"] == 6


def test_setitem_and_getitem_dunder():
    """__setitem__ and __getitem__ work together for item assignment/access."""
    env = run("""
class Store:
    def __init__():
        self.d = {}
    def __setitem__(k, v):
        self.d[k] = v
    def __getitem__(k):
        return self.d[k]

s = Store()
s["x"] = 5
result = s["x"]
""")
    assert env["result"] == 5


def test_no_getitem_dunder_raises_type_error():
    """Indexing an instance without __getitem__ raises a catchable TypeError."""
    env = run("""
class Bare:
    def __init__():
        pass
caught = false
try:
    b = Bare()
    r = b[0]
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_no_setitem_dunder_raises_type_error():
    """Item-assigning an instance without __setitem__ raises a catchable TypeError."""
    env = run("""
class Bare:
    def __init__():
        pass
caught = false
try:
    b = Bare()
    b[0] = 1
except TypeError:
    caught = true
""")
    assert env["caught"] is True


# ── __lt__ dispatch in sorted()/min()/max() ────────────────────────────────

def test_sorted_dispatches_lt_on_instances():
    env = run("""
class P:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v
items = [P(3), P(1), P(2)]
r = [p.v for p in sorted(items)]
""")
    assert env["r"] == [1, 2, 3]


def test_sorted_reverse_dispatches_lt_on_instances():
    env = run("""
class P:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v
items = [P(3), P(1), P(2)]
r = [p.v for p in sorted(items, reverse=true)]
""")
    assert env["r"] == [3, 2, 1]


def test_min_max_dispatch_lt_on_instances():
    env = run("""
class P:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v
items = [P(3), P(1), P(2)]
r = [min(items).v, max(items).v]
""")
    assert env["r"] == [1, 3]


# ── __eq__/__hash__ dispatch for set/dict usage ─────────────────────────────

def test_instance_usable_as_set_element_via_eq_and_hash():
    env = run("""
class Box:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v
    def __hash__():
        return self.v

b1 = Box(1)
b2 = Box(1)
s = set()
s.add(b1)
r = [b2 in s, len(s)]
""")
    assert env["r"] == [True, 1]


def test_instance_usable_as_dict_key_via_eq_and_hash():
    env = run("""
class Box:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v
    def __hash__():
        return self.v

d = {}
d[Box(1)] = "hello"
r = d[Box(1)]
""")
    assert env["r"] == "hello"


def test_instance_without_eq_hash_uses_identity():
    env = run("""
class Bare:
    def __init__():
        pass
a = Bare()
b = Bare()
r = [a == a, a == b]
""")
    assert env["r"] == [True, False]


# ── __call__ dispatch ────────────────────────────────────────────────────────

def test_call_dunder_makes_instance_callable():
    env = run("""
class Adder:
    def __init__(n):
        self.n = n
    def __call__(x):
        return x + self.n
a = Adder(5)
r = a(10)
""")
    assert env["r"] == 15


def test_non_callable_instance_still_raises():
    env = run("""
class Bare:
    def __init__():
        pass
b = Bare()
caught = false
try:
    b(1)
except Exception:
    caught = true
r = caught
""")
    assert env["caught"] is True


# ── __neg__ unary dispatch ───────────────────────────────────────────────────

def test_neg_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __neg__():
        return N(-self.v)
n = N(5)
r = (-n).v
""")
    assert env["r"] == -5


def test_neg_without_dunder_raises_type_error():
    env = run("""
class Bare:
    def __init__():
        pass
b = Bare()
caught = false
try:
    x = -b
except TypeError:
    caught = true
r = caught
""")
    assert env["caught"] is True


# ── augmented assignment (__iadd__ etc.) dispatch ───────────────────────────

def test_iadd_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __iadd__(other):
        self.v = self.v + other
        return self
n = N(5)
n += 3
r = n.v
""")
    assert env["r"] == 8


def test_iadd_falls_back_to_add_when_missing():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __add__(other):
        return N(self.v + other)
n = N(5)
n += 3
r = n.v
""")
    assert env["r"] == 8


def test_iadd_notimplemented_falls_back_to_add():
    # Returning NotImplemented from __iadd__ must fall back to __add__ /
    # __radd__ like CPython, not make `n += 3` evaluate to the sentinel.
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __iadd__(other):
        return NotImplemented
    def __add__(other):
        return N(self.v + other)
n = N(5)
n += 3
r = n.v
""")
    assert env["r"] == 8


def test_iadd_notimplemented_without_add_raises_type_error():
    with pytest.raises(Exception) as exc_info:
        run("""
class N:
    def __iadd__(other):
        return NotImplemented
n = N()
n += 3
""")
    assert "type" in str(exc_info.value).lower() or "unsupported" in str(exc_info.value).lower()


def test_ior_notimplemented_falls_back_to_or():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __ior__(other):
        return NotImplemented
    def __or__(other):
        return N(self.v | other)
n = N(4)
n |= 1
r = n.v
""")
    assert env["r"] == 5


def test_imatmul_notimplemented_falls_back_to_matmul():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __imatmul__(other):
        return NotImplemented
    def __matmul__(other):
        return N(self.v * other)
n = N(3)
n @= 5
r = n.v
""")
    assert env["r"] == 15


# ── __str__ dispatch in f-strings ────────────────────────────────────────────

def test_str_falls_back_to_repr_when_no_str_dunder():
    env = run("""
class N:
    def __repr__():
        return "N!"
n = N()
r = str(n)
""")
    assert env["r"] == "N!"


def test_fstring_falls_back_to_repr_when_no_str_dunder():
    env = run("""
class N:
    def __repr__():
        return "N!"
n = N()
r = f"{n}"
""")
    assert env["r"] == "N!"


def test_str_prefers_str_dunder_over_repr():
    env = run("""
class N:
    def __str__():
        return "str!"
    def __repr__():
        return "repr!"
n = N()
r = str(n)
""")
    assert env["r"] == "str!"


def test_fstring_dispatches_str_dunder():
    env = run("""
class N:
    def __str__():
        return "N!"
n = N()
r = f"val={n}"
""")
    assert env["r"] == "val=N!"


# ── __pos__ unary dispatch ───────────────────────────────────────────────────

def test_pos_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __pos__():
        return N(self.v)
n = N(-5)
r = (+n).v
""")
    assert env["r"] == -5


def test_unary_plus_on_plain_int_still_works():
    env = run("r = +5\n")
    assert env["r"] == 5


# ── __abs__ dispatch via abs() ───────────────────────────────────────────────

def test_abs_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __abs__():
        return N(abs(self.v))
n = N(-5)
r = abs(n).v
""")
    assert env["r"] == 5


def test_abs_on_plain_int_still_works():
    env = run("r = abs(-7)\n")
    assert env["r"] == 7


# ── bitwise dunder dispatch (__or__/__and__/__xor__/__lshift__/__rshift__) ──

def test_or_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __or__(o):
        return N(self.v | o)
n = N(4)
r = (n | 1).v
""")
    assert env["r"] == 5


def test_lshift_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __lshift__(o):
        return N(self.v << o)
n = N(1)
r = (n << 3).v
""")
    assert env["r"] == 8


def test_ior_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __ior__(o):
        self.v = self.v | o
        return self
n = N(4)
n |= 1
r = n.v
""")
    assert env["r"] == 5


def test_plain_int_bitwise_ops_still_work():
    env = run("r = [5 | 2, 5 & 2, 5 ^ 2, 1 << 3, 8 >> 2]\n")
    assert env["r"] == [7, 0, 7, 8, 2]


def test_dict_union_operator_still_works():
    env = run('r = {"a": 1} | {"b": 2}\n')
    assert env["r"] == {"a": 1, "b": 2}


# ── __round__/__divmod__ dispatch ───────────────────────────────────────────

def test_round_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __round__(ndigits):
        return N(round(self.v, ndigits))
n = N(3.14159)
r = round(n, 2).v
""")
    assert env["r"] == 3.14


def test_round_dunder_no_ndigits_omits_argument():
    # CPython calls __round__() with zero arguments when ndigits is
    # omitted (or None); passing a spurious None made ordinary
    # `def __round__(self):` methods raise TypeError.
    env = run("""
class ZeroArg:
    def __round__():
        return 7

z = round(ZeroArg())

class Recorder:
    def __round__(ndigits=null):
        return ndigits

d1 = round(Recorder())
d2 = round(Recorder(), null)
d3 = round(Recorder(), 2)

caught = false
try:
    round(ZeroArg(), 2)
except TypeError:
    caught = true
""")
    assert env["z"] == 7
    assert env["d1"] is None
    assert env["d2"] is None
    assert env["d3"] == 2
    assert env["caught"] is True


def test_divmod_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __divmod__(o):
        return (self.v // o, self.v % o)
n = N(7)
r = divmod(n, 2)
""")
    assert env["r"] == (3, 1)


def test_round_and_divmod_on_plain_numbers_still_work():
    env = run("r = [round(3.14159, 2), round(3.7), divmod(7, 2)]\n")
    assert env["r"] == [3.14, 4, (3, 1)]


# ── __getattr__ fallback dispatch ───────────────────────────────────────────

def test_getattr_dunder_fallback_dispatch():
    env = run("""
class Proxy:
    def __init__():
        pass
    def __getattr__(name):
        return "dyn:" + name
p = Proxy()
r = p.whatever
""")
    assert env["r"] == "dyn:whatever"


def test_normal_attr_takes_priority_over_getattr():
    env = run("""
class Proxy:
    def __init__():
        self.x = 1
    def __getattr__(name):
        return "dyn:" + name
p = Proxy()
r = [p.x, p.y]
""")
    assert env["r"] == [1, "dyn:y"]


def test_le_ge_gt_derived_from_lt_and_eq():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __lt__(o):
        return self.v < o.v
    def __eq__(o):
        return self.v == o.v
a = N(1)
b = N(2)
c = N(1)
r = [a <= b, a >= b, b <= a, a > b, b > a, a <= c, a >= c]
""")
    assert env["r"] == [True, False, False, False, True, True, True]


def test_gt_defined_directly_takes_priority():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __gt__(o):
        return self.v > o.v
a = N(2)
b = N(1)
r = a > b
""")
    assert env["r"] is True


def test_getitem_dunder_dispatched_for_slice_syntax():
    env = run("""
class Seq:
    def __init__(items):
        self.items = items
    def __getitem__(idx):
        return self.items[idx]
s = Seq([1, 2, 3, 4, 5])
r = s[1:3]
""")
    assert env["r"] == [2, 3]


def test_plain_list_slicing_still_works():
    env = run("r = [1, 2, 3, 4, 5][1:3]\n")
    assert env["r"] == [2, 3]


def test_reversed_dunder_dispatch():
    env = run("""
class Seq:
    def __init__(items):
        self.items = items
    def __reversed__():
        return reversed(self.items)
s = Seq([1, 2, 3])
r = list(reversed(s))
""")
    assert env["r"] == [3, 2, 1]


def test_reversed_falls_back_to_iter_when_no_reversed_dunder():
    env = run("""
class Seq:
    def __init__(items):
        self.items = items
    def __iter__():
        return iter(self.items)
s = Seq([1, 2, 3])
r = list(reversed(s))
""")
    assert env["r"] == [3, 2, 1]


def test_reversed_on_plain_list_still_works():
    env = run("r = list(reversed([1, 2, 3]))\n")
    assert env["r"] == [3, 2, 1]


def test_index_dunder_dispatch_for_list_indexing():
    env = run("""
class I:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v
lst = [10, 20, 30]
i = I(1)
r = lst[i]
""")
    assert env["r"] == 20


def test_plain_int_indexing_still_works():
    env = run("r = [10, 20, 30][1]\n")
    assert env["r"] == 20


def test_contains_falls_back_to_iter():
    env = run("""
class Bag:
    def __init__():
        self.items = [1, 2, 3]
    def __iter__():
        return iter(self.items)
b = Bag()
r = 2 in b
""")
    assert env["r"] is True


def test_in_still_raises_for_non_iterable_non_contains():
    env = run("""
class Bare:
    def __init__():
        pass
b = Bare()
caught = false
try:
    x = 2 in b
except Exception:
    caught = true
r = caught
""")
    assert env["caught"] is True


def test_sum_dispatches_add_dunder_with_start_value():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __add__(o):
        ov = o.v if hasattr(o, "v") else o
        return N(self.v + ov)
r = sum([N(1), N(2), N(3)], N(0)).v
""")
    assert env["r"] == 6


def test_sum_plain_list_and_start_still_work():
    env = run("r = [sum([1, 2, 3]), sum([1, 2, 3], 10)]\n")
    assert env["r"] == [6, 16]


def test_sum_bare_genexpr_still_works():
    env = run("x = sum(n * n for n in range(5))\n")
    assert env["x"] == 30


def test_delitem_dunder_dispatch():
    env = run("""
class Seq:
    def __init__(items):
        self.items = items
    def __delitem__(idx):
        del self.items[idx]
s = Seq([1, 2, 3])
del s[1]
r = s.items
""")
    assert env["r"] == [1, 3]


def test_no_delitem_dunder_raises_type_error():
    env = run("""
class Bare:
    def __init__():
        pass
b = Bare()
caught = false
try:
    del b[0]
except TypeError:
    caught = true
r = caught
""")
    assert env["caught"] is True


def test_plain_list_and_dict_del_still_work():
    env = run("""
lst = [1, 2, 3]
del lst[1]
d = {"a": 1, "b": 2}
del d["a"]
r = [lst, d]
""")
    assert env["r"] == [[1, 3], {"b": 2}]


def test_type_of_instance_equals_dunder_class():
    env = run("""
class A:
    def __init__():
        pass
a = A()
r = type(a) == a.__class__
""")
    assert env["r"] is True


def test_type_of_instance_is_constructible():
    env = run("""
class A:
    def __init__(v):
        self.v = v
a = A(5)
T = type(a)
b = T(10)
r = b.v
""")
    assert env["r"] == 10


def test_type_on_primitives_still_returns_name_string():
    env = run('r = [type(1), type("x"), type([1]), type({}), type(null), type(1.0), type(true)]\n')
    assert env["r"] == ["int", "str", "list", "dict", "NoneType", "float", "bool"]


def test_format_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __format__(spec):
        return "N<" + str(self.v) + ">"
n = N(5)
r = format(n, "")
""")
    assert env["r"] == "N<5>"


def test_fstring_format_spec_dispatches_format_dunder():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __format__(spec):
        return "fmt:" + spec
n = N(5)
r = f"{n:xyz}"
""")
    assert env["r"] == "fmt:xyz"


def test_format_on_plain_values_still_works():
    env = run('r = [format(3.14159, ".2f"), format(5, "")]\n')
    assert env["r"] == ["3.14", "5"]


def test_str_format_method_dispatches_format_dunder():
    # Regression: "{}".format(x) (the real Python str.format method,
    # called directly rather than through EL's own format()/f-string
    # dispatch paths) never saw ELInstance's __format__ at all, since
    # ELInstance carried no actual Python-level __format__ method - it
    # fell through to object.__format__, which rejects any non-empty
    # format spec outright.
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __format__(spec):
        if spec == "F":
            return "N-F:" + str(self.v)
        return "N:" + str(self.v)
n = N(5)
r1 = "{}".format(n)
r2 = "{:F}".format(n)
""")
    assert env["r1"] == "N:5"
    assert env["r2"] == "N-F:5"


def test_hash_dunder_dispatch():
    env = run("""
class N:
    def __init__(v):
        self.v = v
    def __hash__():
        return self.v
n = N(5)
r = hash(n)
""")
    assert env["r"] == 5


def test_hash_on_plain_values_still_works():
    env = run('r = [hash(5) == hash(5), hash("x") == hash("x")]\n')
    assert env["r"] == [True, True]


def test_hash_dunder_returning_a_hash_result_is_not_rehashed():
    # Regression test: hash(obj) re-hashed whatever a custom __hash__
    # dunder returned (`hash(r)` instead of just `r`), silently
    # corrupting any __hash__ that itself returns a hash() result (e.g.
    # `return hash(self.value)`, delegating to a wrapped value) - large
    # Python ints aren't fixed points of hash() (hash(n) != n once n
    # exceeds the Mersenne-prime hash modulus), so real Python's
    # identity-preserving behavior (hash(obj) returns exactly what
    # __hash__() returned when it's an int) was being broken.
    env = run("""
class Box:
    def __init__(v):
        self.v = v
    def __hash__():
        return hash(self.v)
b = Box("some string long enough that hash(hash(x)) != hash(x)")
r_matches = hash(b) == hash(b.v)
""")
    assert env["r_matches"] is True


def test_hash_null_marks_class_unhashable_with_real_python_message():
    # Regression test: `__hash__ = null` (Python's `__hash__ = None`
    # idiom for marking a class unhashable) raised the generic
    # "'NoneType' object is not callable" (from trying to *call* None
    # via normal dunder dispatch) instead of real Python's dedicated
    # "unhashable type: 'X'" - the one message CPython's hash()
    # builtin specifically special-cases for __hash__ being None.
    env = run("""
class Unhashable:
    __hash__ = null
    def __eq__(other):
        return true

u = Unhashable()
caught = ""
try:
    hash(u)
except TypeError as e:
    caught = str(e)
""")
    assert env["caught"] == "unhashable type: 'Unhashable'"


def test_len_requires_int_return_from_dunder():
    # Regression test: len() called int(r) directly on whatever
    # __len__ returned, raising int()'s own ValueError for a
    # non-numeric string, uncaught/untagged, instead of real Python's
    # catchable TypeError ("'str' object cannot be interpreted as an
    # integer").
    env = run("""
class BadLen:
    def __len__():
        return "notanint"

caught = ""
try:
    len(BadLen())
except TypeError as e:
    caught = str(e)
""")
    assert env["caught"] == "'str' object cannot be interpreted as an integer"


def test_str_requires_str_return_from_dunder():
    env = run("""
class BadStr:
    def __str__():
        return 5

caught = ""
try:
    str(BadStr())
except TypeError as e:
    caught = str(e)
""")
    assert env["caught"] == "__str__ returned non-string (type int)"


def test_bool_requires_bool_return_from_dunder():
    env = run("""
class BadBool:
    def __bool__():
        return "yes"

caught = ""
try:
    bool(BadBool())
except TypeError as e:
    caught = str(e)
""")
    assert env["caught"] == "__bool__ should return bool, returned str"


def test_repr_requires_str_return_from_dunder():
    env = run("""
class BadRepr:
    def __repr__():
        return 5

caught = ""
try:
    repr(BadRepr())
except TypeError as e:
    caught = str(e)
""")
    assert env["caught"] == "__repr__ returned non-string (type int)"


def test_format_requires_str_return_from_dunder():
    env = run("""
class BadFormat:
    def __format__(spec):
        return 5

caught = ""
try:
    format(BadFormat(), "")
except TypeError as e:
    caught = str(e)
""")
    assert env["caught"] == "__format__ must return a str, not int"


def test_fstring_requires_str_return_from_format_dunder():
    # Regression test, same root cause as the format()/repr() cases
    # above but hit via the f-string path specifically: a bare `{v}`
    # with no explicit conversion/spec took an entirely separate code
    # path (InterpString's own inline _el_str helper for a bare
    # expression part, not the FormattedValue-with-spec branch), which
    # had its own, separate unchecked `str(r)` coercion.
    env = run("""
class BadFormat:
    def __format__(spec):
        return 5

caught = ""
try:
    x = f"{BadFormat()}"
except TypeError as e:
    caught = str(e)
""")
    assert env["caught"] == "__format__ must return a str, not int"


def test_vars_builtin_on_instance():
    env = run("""
class N:
    def __init__(v):
        self.v = v
n = N(5)
r = vars(n)
""")
    assert env["r"] == {"v": 5}


def test_dict_attribute_access_on_instance():
    env = run("""
class N:
    def __init__(v):
        self.v = v
n = N(5)
r = n.__dict__
""")
    assert env["r"] == {"v": 5}


def test_tuple_builtin_from_list_and_genexpr():
    env = run("r = [tuple([1, 2, 3]), tuple(), tuple(x * x for x in range(4))]\n")
    assert env["r"] == [(1, 2, 3), (), (0, 1, 4, 9)]


def test_tuple_builtin_on_instance_with_iter():
    env = run("""
class Bag:
    def __init__():
        self.items = [1, 2, 3]
    def __iter__():
        return iter(self.items)
b = Bag()
r = tuple(b)
""")
    assert env["r"] == (1, 2, 3)


def test_raise_builtin_exception_instance_is_catchable():
    env = run("""
caught = false
try:
    raise KeyError("z")
except KeyError:
    caught = true
r = caught
""")
    assert env["r"] is True


def test_raise_builtin_exception_carries_message():
    env = run("""
caught = ""
try:
    raise ValueError("bad")
except ValueError as e:
    caught = str(e)
r = caught
""")
    assert env["r"] == "bad"


def test_class_init_accepts_kwargs():
    env = run("""
class C:
    def __init__(**kwargs):
        self.data = kwargs
c = C(a=1, b=2)
r = c.data
""")
    assert env["r"] == {"a": 1, "b": 2}


def test_class_init_named_params_via_kwargs():
    env = run("""
class P:
    def __init__(x, y):
        self.x = x
        self.y = y
p1 = P(y=2, x=1)
p2 = P(1, y=2)
r = [p1.x, p1.y, p2.x, p2.y]
""")
    assert env["r"] == [1, 2, 1, 2]


def test_no_getattr_dunder_still_raises():
    env = run("""
class Bare:
    def __init__():
        pass
b = Bare()
caught = false
try:
    x = b.missing
except Exception:
    caught = true
r = caught
""")
    assert env["caught"] is True


def test_slice_assignment_dispatches_setitem():
    env = run("""
class Seq:
    def __init__(items):
        self.items = items
    def __setitem__(idx, val):
        self.items[idx] = val
s = Seq([1, 2, 3, 4, 5])
s[1:3] = [9, 9]
r = s.items
""")
    assert env["r"] == [1, 9, 9, 4, 5]


def test_slice_deletion_dispatches_delitem():
    env = run("""
class Seq:
    def __init__(items):
        self.items = items
    def __delitem__(idx):
        del self.items[idx]
s = Seq([1, 2, 3, 4, 5])
del s[1:3]
r = s.items
""")
    assert env["r"] == [1, 4, 5]


def test_matmul_dunder_dispatch():
    env = run("""
class M:
    def __init__(v):
        self.v = v
    def __matmul__(o):
        return self.v * o.v
a = M(3)
b = M(4)
r = a @ b
""")
    assert env["r"] == 12


def test_rmatmul_dunder_dispatch():
    env = run("""
class M:
    def __init__(v):
        self.v = v
    def __rmatmul__(o):
        return o * self.v
m = M(3)
r = 4 @ m
""")
    assert env["r"] == 12


def test_matmul_without_dunder_raises_type_error():
    env = run("""
caught = false
try:
    x = 1 @ 2
except TypeError:
    caught = true
r = caught
""")
    assert env["r"] is True


def test_imatmul_dunder_dispatch():
    env = run("""
class M:
    def __init__(v):
        self.v = v
    def __imatmul__(o):
        self.v = self.v * o.v
        return self
a = M(3)
b = M(4)
a @= b
r = a.v
""")
    assert env["r"] == 12


def test_matmul_aug_assign_falls_back_to_matmul_dunder():
    env = run("""
class M:
    def __init__(v):
        self.v = v
    def __matmul__(o):
        return M(self.v * o.v)
a = M(3)
b = M(4)
a @= b
r = a.v
""")
    assert env["r"] == 12


def test_decorator_at_still_parses_correctly():
    env = run("""
@staticmethod
def f():
    return 5
class C:
    g = f
r = C.g()
""")
    assert env["r"] == 5


def test_bool_dunder_dispatch_builtin():
    env = run("""
class Empty:
    def __bool__():
        return false
e = Empty()
r = bool(e)
""")
    assert env["r"] is False


def test_bool_dunder_dispatch_if_statement():
    env = run("""
class Empty:
    def __bool__():
        return false
e = Empty()
if e:
    r = "truthy"
else:
    r = "falsy"
""")
    assert env["r"] == "falsy"


def test_bool_dunder_dispatch_not_operator():
    env = run("""
class Empty:
    def __bool__():
        return false
e = Empty()
r = not e
""")
    assert env["r"] is True


def test_bool_falls_back_to_len_dunder_when_no_bool_dunder():
    env = run("""
class Box:
    def __init__():
        self.items = []
    def __len__():
        return len(self.items)
b = Box()
r = bool(b)
""")
    assert env["r"] is False


def test_bool_defaults_true_without_bool_or_len_dunder():
    env = run("""
class Plain:
    pass
p = Plain()
r = bool(p)
""")
    assert env["r"] is True


def test_issubclass_bool_int_still_works_after_bool_builtin_change():
    env = run('r = issubclass(bool, int)')
    assert env["r"] is True


def test_print_dispatches_repr_dunder(capsys):
    run("""
class V:
    def __init__(x):
        self.x = x
    def __repr__():
        return f"V({self.x})"
v = V(5)
print(v)
""")
    captured = capsys.readouterr()
    assert captured.out == "V(5)\n"


def test_print_dispatches_str_dunder_over_repr(capsys):
    run("""
class V:
    def __init__(x):
        self.x = x
    def __str__():
        return "str-form"
    def __repr__():
        return "repr-form"
v = V(5)
print(v)
""")
    captured = capsys.readouterr()
    assert captured.out == "str-form\n"


def test_print_falls_back_to_default_without_str_or_repr(capsys):
    run("""
class Plain:
    pass
p = Plain()
print(p)
""")
    captured = capsys.readouterr()
    assert "Plain object at" in captured.out


def test_list_spread_dispatches_iter_dunder():
    env = run("""
class Pair:
    def __init__(a, b):
        self.a = a
        self.b = b
    def __iter__():
        return iter([self.a, self.b])
p = Pair(1, 2)
r = [*p, 3]
""")
    assert env["r"] == [1, 2, 3]


def test_tuple_destructure_assign_dispatches_iter_dunder():
    env = run("""
class Pair:
    def __init__(a, b):
        self.a = a
        self.b = b
    def __iter__():
        return iter([self.a, self.b])
p = Pair(1, 2)
x, y = p
""")
    assert env["x"] == 1
    assert env["y"] == 2


def test_print_list_of_instances_dispatches_repr_for_each_element(capsys):
    run("""
class V:
    def __init__(x):
        self.x = x
    def __repr__():
        return f"V({self.x})"
l = [V(1), V(2)]
print(l)
""")
    captured = capsys.readouterr()
    assert captured.out == "[V(1), V(2)]\n"


def test_print_dict_with_instance_value_dispatches_repr(capsys):
    run("""
class V:
    def __init__(x):
        self.x = x
    def __repr__():
        return f"V({self.x})"
d = {"a": V(3)}
print(d)
""")
    captured = capsys.readouterr()
    assert captured.out == "{'a': V(3)}\n"


def test_eq_returning_notimplemented_falls_back_to_identity():
    env = run("""
class C:
    def __init__(v):
        self.v = v
    def __eq__(other):
        if not isinstance(other, C):
            return NotImplemented
        return self.v == other.v
a = C(1)
r1 = (a == 5)
r2 = (a == C(1))
r3 = (a == a)
""")
    assert env["r1"] is False
    assert env["r2"] is True
    assert env["r3"] is True


def test_eq_returning_notimplemented_tries_reflected_eq():
    env = run("""
class C:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return NotImplemented
class D:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v
c = C(1)
d = D(1)
r = (c == d)
""")
    assert env["r"] is True


def test_getitem_fallback_iteration_without_iter_dunder():
    env = run("""
class Seq:
    def __init__(items):
        self.items = items
    def __getitem__(i):
        return self.items[i]
s = Seq([10, 20, 30])
r = [x for x in s]
""")
    assert env["r"] == [10, 20, 30]


def test_getitem_fallback_iteration_stops_on_explicit_index_error():
    env = run("""
class Seq:
    def __getitem__(i):
        if i >= 2:
            raise IndexError("stop")
        return i * 10
s = Seq()
r = [x for x in s]
""")
    assert env["r"] == [0, 10]


def test_no_iter_or_getitem_raises_catchable_type_error():
    env = run("""
class Plain:
    pass
p = Plain()
caught = false
try:
    for x in p:
        pass
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_setattr_dunder_dispatch():
    env = run("""
class Logger:
    def __init__():
        self.log = []
    def __setattr__(name, value):
        self.__dict__[name] = value
l = Logger()
l.x = 5
r = l.x
""")
    assert env["r"] == 5


def test_setattr_dunder_can_raise_to_prevent_mutation():
    env = run("""
class Frozen:
    def __init__():
        object.__setattr__(self, "value", 1)
    def __setattr__(name, value):
        raise AttributeError("frozen")

f = Frozen()
caught = false
try:
    f.value = 2
except AttributeError:
    caught = true
r = f.value
""")
    assert env["caught"] is True
    assert env["r"] == 1


def test_object_setattr_bypasses_custom_setattr():
    env = run("""
class Frozen:
    def __init__():
        object.__setattr__(self, "value", 1)
    def __setattr__(name, value):
        raise AttributeError("frozen")

f = Frozen()
r = f.value
""")
    assert env["r"] == 1


def test_class_attribute_set_to_null_is_still_findable():
    # Regression: ELClass.get_attr used `val is None` as its "not found"
    # sentinel, which collided with a class attribute whose actual value
    # is null/None (e.g. `_instance = null`), making it falsely appear
    # not to exist.
    env = run("""
class C:
    x = null
r = C.x
has = hasattr(C, "x")
""")
    assert env["r"] is None
    assert env["has"] is True


def test_getattribute_dunder_dispatch():
    env = run("""
class Meter:
    def __init__(value):
        self.value = value
    def __getattribute__(name):
        if name == "value":
            return object.__getattribute__(self, "value") * 100
        return object.__getattribute__(self, name)
m = Meter(2)
r = m.value
""")
    assert env["r"] == 200


def test_new_dunder_implements_singleton_pattern():
    env = run("""
class Singleton:
    _instance = null
    def __new__():
        if cls._instance is null:
            cls._instance = object.__new__(cls)
        return cls._instance
    def __init__():
        pass
s1 = Singleton()
s2 = Singleton()
r = (s1 is s2)
""")
    assert env["r"] is True


def test_new_dunder_runs_init_on_returned_instance():
    env = run("""
class C:
    def __new__(v):
        return object.__new__(cls)
    def __init__(v):
        self.v = v
c = C(5)
r = c.v
""")
    assert env["r"] == 5


def test_fstring_no_spec_dispatches_format_dunder_before_str():
    env = run("""
class V:
    def __init__(x):
        self.x = x
    def __format__(spec):
        return "fmt:" + str(self.x)
v = V(5)
r = f"{v}"
""")
    assert env["r"] == "fmt:5"


def test_call_dunder_dispatch_with_kwargs():
    env = run("""
class Weird:
    def __call__(*args, **kwargs):
        return kwargs
w = Weird()
r = w(1, 2, x=3)
""")
    assert env["r"] == {"x": 3}


def test_call_dunder_dispatch_with_named_params_and_kwargs():
    env = run("""
class Adder:
    def __call__(a, b):
        return a + b
w = Adder()
r = w(a=1, b=2)
""")
    assert env["r"] == 3


def test_pow_builtin_with_modulo_dispatches_dunder():
    env = run("""
class P:
    def __init__(v):
        self.v = v
    def __pow__(other, modulo=null):
        if modulo is null:
            return self.v ** other
        return (self.v ** other) % modulo
p = P(2)
r2 = p ** 10
r3 = pow(p, 10, 1000)
""")
    assert env["r2"] == 1024
    assert env["r3"] == 24


def test_list_sort_without_key_uses_lt_dunder():
    env = run("""
class C:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v
items = [C(3), C(1), C(2)]
items.sort()
r = [c.v for c in items]
""")
    assert env["r"] == [1, 2, 3]


def test_min_max_without_key_use_lt_dunder():
    env = run("""
class C:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v
items = [C(3), C(1), C(2)]
r_min = min(items).v
r_max = max(items).v
""")
    assert env["r_min"] == 1
    assert env["r_max"] == 3


def test_le_ge_gt_derived_from_lt_and_eq_at_python_level():
    env = run("""
class C:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v
    def __eq__(other):
        return self.v == other.v
a = C(1)
b = C(2)
r_le = sorted([b, a], key=lambda c: c.v) == [a, b]
""")
    assert env["r_le"] is True


def test_arithmetic_raises_type_error_when_both_sides_notimplemented():
    # Regression: the fast-path arithmetic dispatch (+, -, *, /, //, %,
    # **) only checked `r is not _MISSING` before returning, so when a
    # class's __add__ (and the other side's __radd__) both explicitly
    # returned NotImplemented, the literal NotImplemented sentinel was
    # returned as the *result* of `a + b` instead of raising TypeError
    # like Python's own `+` does.
    with pytest.raises(Exception) as exc_info:
        run("""
class AlwaysNotImplemented:
    def __add__(other):
        return NotImplemented
    def __radd__(other):
        return NotImplemented

x = AlwaysNotImplemented() + 5
""")
    assert "type" in str(exc_info.value).lower() or "unsupported" in str(exc_info.value).lower()


def test_arithmetic_falls_back_to_reflected_when_notimplemented():
    env = run("""
class Coerce:
    def __init__(v):
        self.v = v
    def __add__(other):
        return NotImplemented
    def __radd__(other):
        return other + self.v
    def __repr__():
        return "Coerce(" + str(self.v) + ")"

r = 3 + Coerce(5)
""")
    assert env["r"] == 8


def test_bitwise_raises_type_error_when_both_sides_notimplemented():
    with pytest.raises(Exception) as exc_info:
        run("""
class AlwaysNotImplemented:
    def __or__(other):
        return NotImplemented
    def __ror__(other):
        return NotImplemented

x = AlwaysNotImplemented() | 5
""")
    assert "type" in str(exc_info.value).lower() or "unsupported" in str(exc_info.value).lower()


def test_bitwise_falls_back_to_reflected_when_notimplemented():
    env = run("""
class Coerce:
    def __init__(v):
        self.v = v
    def __or__(other):
        return NotImplemented
    def __ror__(other):
        return other | self.v

r = 4 | Coerce(1)
""")
    assert env["r"] == 5


def test_arithmetic_type_error_names_the_el_class_not_elinstance():
    """`celsius_obj + "x"` (only one side an ELInstance, with no
    matching __add__/__radd__ dunder) previously raised Python's raw
    "unsupported operand type(s) for +: 'ELInstance' and 'str'" -
    leaking the interpreter's internal wrapper type name instead of
    the EL class's own name, e.g. 'Celsius'.
    """
    env = run("""
class Celsius:
    def __init__(degrees):
        self.degrees = degrees

c = Celsius(10)
msg1 = ""
try:
    c + "x"
except TypeError as e:
    msg1 = str(e)

msg2 = ""
try:
    5 + c
except TypeError as e:
    msg2 = str(e)
""")
    assert env["msg1"] == "unsupported operand type(s) for +: 'Celsius' and 'str'"
    assert env["msg2"] == "unsupported operand type(s) for +: 'int' and 'Celsius'"


def test_len_error_names_the_el_class_not_elinstance():
    """len(obj) on an instance with no __len__ previously raised
    Python's raw "object of type 'ELInstance' has no len()" - leaking
    the interpreter's internal wrapper type name instead of the EL
    class's own name, e.g. 'Foo'.
    """
    env = run("""
class Foo:
    def __init__(v):
        self.v = v

f = Foo(5)
msg = ""
try:
    len(f)
except TypeError as e:
    msg = str(e)
""")
    assert env["msg"] == "object of type 'Foo' has no len()"


def test_abs_and_comparison_type_errors_name_the_el_class_not_elinstance():
    """abs(obj) and obj < obj2 (no matching dunders) previously raised
    Python's raw TypeErrors naming the interpreter's internal
    'ELInstance' wrapper type instead of the EL class itself.
    """
    env = run("""
class Foo:
    def __init__(v):
        self.v = v

f = Foo(5)
msg1 = ""
try:
    abs(f)
except TypeError as e:
    msg1 = str(e)

msg2 = ""
try:
    f < f
except TypeError as e:
    msg2 = str(e)
""")
    assert env["msg1"] == "bad operand type for abs(): 'Foo'"
    assert env["msg2"] == "'<' not supported between instances of 'Foo' and 'Foo'"


def test_gt_derived_from_lt_notimplemented_raises_type_error():
    """`5 > obj` derives from obj.__lt__ when __gt__ is absent; a
    NotImplemented return from __lt__ must not be returned verbatim as
    the result of `>` - it falls through to a TypeError like any other
    unsupported comparison.
    """
    env = run("""
class Lt:
    def __lt__(o):
        return NotImplemented

caught = false
try:
    x = 5 > Lt()
except TypeError:
    caught = true
r = caught
""")
    assert env["r"] is True


def test_le_ge_derived_from_lt_notimplemented_raises_type_error():
    """`<=`/`>=` derived from a __lt__ returning NotImplemented must not
    evaluate the sentinel's truthiness - it raises TypeError instead."""
    env = run("""
class Lt:
    def __lt__(o):
        return NotImplemented
    def __le__(o):
        return NotImplemented
    def __ge__(o):
        return NotImplemented

caught_le = false
try:
    x = 5 <= Lt()
except TypeError:
    caught_le = true

a = Lt()
b = Lt()
caught_ge = false
try:
    y = a >= b
except TypeError:
    caught_ge = true
""")
    assert env["caught_le"] is True
    assert env["caught_ge"] is True


def test_in_coerces_contains_result_to_bool():
    """`x in obj` always produces a bool in Python; a truthy/falsy
    non-bool return from __contains__ (e.g. 1/0) must be coerced, not
    returned verbatim."""
    env = run("""
class Truthy:
    def __contains__(item):
        return 1
class Falsy:
    def __contains__(item):
        return []
class Boolish:
    def __bool__():
        return true
class ReturnsObj:
    def __contains__(item):
        return Boolish()

t = (1 in Truthy())
f = (1 in Falsy())
o = (1 in ReturnsObj())
""")
    assert env["t"] is True
    assert env["f"] is False
    assert env["o"] is True


def test_hash_requires_int_return_from_dunder():
    """A custom __hash__ returning a non-int must raise TypeError, like
    CPython, instead of falling back to hash(value) of whatever object it
    returned (which silently produced a hash of the string/object)."""
    env = run("""
class BadHash:
    def __hash__():
        return "notanint"

caught = false
try:
    hash(BadHash())
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_truthiness_validates_len_return_type():
    """Truthiness via __len__ (no __bool__) must reject a non-int __len__
    return value with TypeError, matching len() and CPython's
    PyObject_IsTrue, instead of bool()-coercing it."""
    env = run("""
class BadLen:
    def __len__():
        return "3"

caught = false
try:
    if BadLen():
        x = 1
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_truthiness_rejects_negative_len():
    """Truthiness via __len__ must reject a negative __len__ return value
    with ValueError, matching len() and CPython, instead of treating it
    as truthy."""
    env = run("""
class NegLen:
    def __len__():
        return -1

caught = false
try:
    if NegLen():
        x = 1
except ValueError:
    caught = true
""")
    assert env["caught"] is True
