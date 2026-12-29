"""In-place set/dict augmented assignment with an ELInstance iterable on the right.

Regression test: `_try_builtin_aug_assign` only accepted a raw Python set/dict
for the in-place set operators (|=, &=, -=, ^=) and dict |=, so
`my_set |= el_iterable_instance` fell through to a binary op that crashed with
a TypeError instead of consuming the instance via its __iter__ (the way list
+= already did).
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


BAG = """
class Bag:
    def __init__(items):
        self.items = items
    def __iter__():
        return iter(self.items)
"""


def test_set_ior_with_el_iterable():
    env = run(BAG + """
s = {1, 2, 3}
b = Bag([3, 4])
s |= b
r = sorted(s)
""")
    assert env["r"] == [1, 2, 3, 4]


def test_set_iand_with_el_iterable():
    env = run(BAG + """
s = {1, 2, 3}
b = Bag([2, 3, 4])
s &= b
r = sorted(s)
""")
    assert env["r"] == [2, 3]


def test_set_isub_with_el_iterable():
    env = run(BAG + """
s = {1, 2, 3}
b = Bag([2])
s -= b
r = sorted(s)
""")
    assert env["r"] == [1, 3]


def test_set_ixor_with_el_iterable():
    env = run(BAG + """
s = {1, 2, 3}
b = Bag([3, 4])
s ^= b
r = sorted(s)
""")
    assert env["r"] == [1, 2, 4]


def test_dict_ior_with_el_iterable_pairs():
    env = run("""
class Pairs:
    def __init__(ps):
        self.ps = ps
    def __iter__():
        return iter(self.ps)

d = {"a": 1}
p = Pairs([("b", 2), ("c", 3)])
d |= p
r = sorted(d.keys())
""")
    assert env["r"] == ["a", "b", "c"]


def test_set_ior_non_iterable_el_instance_still_errors():
    env = run("""
class NotIterable:
    def __init__():
        self.x = 1

s = {1, 2}
b = NotIterable()
err = null
try:
    s |= b
except TypeError:
    err = "TypeError"
r = err
""")
    assert env["r"] == "TypeError"
