"""CPython's subclass rule for reflected operator dunders.

Arithmetic/bitwise/matmul: if type(right) is a proper subclass of
type(left) and provides a DIFFERENT implementation of the reflected
dunder than type(left) does, right's reflected method is tried BEFORE
left's non-reflected method.

Rich comparisons: the reflected comparison of ANY proper-subclass right
operand has priority (even when inherited).

Verified against CPython 3.x.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_subclass_reflected_radd_overrides_priority():
    env = run("""
class A:
    def __add__(o): return "A.add"
    def __radd__(o): return "A.radd"
class B(A):
    def __radd__(o): return "B.radd"
r = A() + B()
""")
    assert env["r"] == "B.radd"


def test_subclass_without_reflected_override_uses_left():
    env = run("""
class A:
    def __add__(o): return "A.add"
    def __radd__(o): return "A.radd"
class B(A):
    pass
r = A() + B()
""")
    assert env["r"] == "A.add"


def test_subclass_adding_only_radd_has_priority():
    env = run("""
class A:
    def __add__(o): return "A.add"
class B(A):
    def __radd__(o): return "B.radd"
r = A() + B()
""")
    assert env["r"] == "B.radd"


def test_subclass_overriding_add_does_not_get_priority():
    env = run("""
class A:
    def __add__(o): return "A.add"
class B(A):
    def __add__(o): return "B.add"
r = A() + B()
""")
    assert env["r"] == "A.add"


def test_subclass_reflected_called_at_most_once():
    env = run("""
calls = []
class A:
    def __add__(o):
        calls.append("A.add")
        return NotImplemented
class B(A):
    def __radd__(o):
        calls.append("B.radd")
        return NotImplemented
try:
    A() + B()
except TypeError:
    pass
r = calls
""")
    assert env["r"] == ["B.radd", "A.add"]


def test_bitwise_subclass_reflected_priority():
    env = run("""
class A:
    def __or__(o): return "A.or"
class B(A):
    def __ror__(o): return "B.ror"
r = A() | B()
""")
    assert env["r"] == "B.ror"


def test_matmul_subclass_reflected_priority():
    env = run("""
class A:
    def __matmul__(o): return "A.mm"
class B(A):
    def __rmatmul__(o): return "B.rmm"
r = A() @ B()
""")
    assert env["r"] == "B.rmm"


def test_comparison_subclass_reflected_priority():
    env = run("""
class A:
    def __lt__(o): return "A.lt"
class B(A):
    def __gt__(o): return "B.gt"
r = A() < B()
""")
    assert env["r"] == "B.gt"


def test_comparison_subclass_inherited_reflected_still_priority():
    env = run("""
class E:
    def __lt__(o): return "E.lt"
    def __gt__(o): return "E.gt"
class F(E):
    pass
r = E() < F()
""")
    assert env["r"] == "E.gt"


def test_eq_subclass_reflected_priority():
    env = run("""
class G:
    def __eq__(o): return "G.eq"
class H(G):
    def __eq__(o): return "H.eq"
r = G() == H()
""")
    assert env["r"] == "H.eq"


def test_unrelated_class_uses_left_first():
    env = run("""
class A:
    def __add__(o): return "A.add"
class B:
    def __radd__(o): return "B.radd"
r = A() + B()
""")
    assert env["r"] == "A.add"
