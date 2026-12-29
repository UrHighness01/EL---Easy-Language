"""del (a, b) targets and starred attribute/subscript targets.

CPython allows:
- `del (a, b)` / `del [a, b]` (parenthesized/bracketed del targets)
- starred targets that are not bare names: `*b.x, y = ...`,
  `a, *d["k"] = ...`, `*(a, b), c = ...`
- implicit tuple RHS after extended unpacking: `*a, b = 1, 2`

EL previously failed on all of these ("del: invalid target",
"Expected ',' after star pattern", "Unexpected token COMMA").
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_del_parenthesized_targets():
    env = run("""
a = 1
b = 2
del (a, b)
r = ["a" in globals(), "b" in globals()]
""")
    assert env["r"] == [False, False]


def test_del_bracketed_targets():
    env = run("""
a = 1
b = 2
del [a, b]
r = "a" in globals()
""")
    assert env["r"] is False


def test_del_nested_tuple_targets():
    env = run("""
a = 1
b = 2
c = 3
del (a, (b, c))
r = ["a" in globals(), "c" in globals()]
""")
    assert env["r"] == [False, False]


def test_del_attr_in_tuple():
    env = run("""
class B: pass
b = B()
b.x = 1
del (b.x,)
r = hasattr(b, "x")
""")
    assert env["r"] is False


def test_starred_attribute_and_subscript_targets_start():
    env = run("""
class B: pass
b = B()
d = {}
*b.x, d["k"] = [1, 2, 3]
r = [b.x, d["k"]]
""")
    assert env["r"] == [[1, 2], 3]


def test_starred_attribute_target_middle():
    env = run("""
class B: pass
b = B()
a, *b.x = [1, 2, 3]
r = [a, b.x]
""")
    assert env["r"] == [1, [2, 3]]


def test_starred_subscript_target_middle():
    env = run("""
d = {}
a, *d["x"] = [1, 2, 3]
r = [a, d["x"]]
""")
    assert env["r"] == [1, [2, 3]]


def test_extended_unpacking_implicit_tuple_rhs():
    env = run("""
*a, b = 1, 2
r = [a, b]
""")
    assert env["r"] == [[1], 2]


def test_starred_tuple_and_list_targets():
    env = run("""
a = null
b = null
c = null
*(a, b), c = [[1, 2], [4, 5], 3]
x = null
y = null
z = null
*[x, y], z = [[1, 2], [4, 5], 3]
r = [a, b, c, x, y, z]
""")
    assert env["r"] == [[1, 2], [4, 5], 3, [1, 2], [4, 5], 3]


def test_starred_trailing_comma():
    env = run("""
*a, = [1, 2]
r = a
""")
    assert env["r"] == [1, 2]
