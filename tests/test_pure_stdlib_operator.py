"""Tests for pure EL operator module (operator.el) - verified against
Python's real operator module (oracle)."""
from __future__ import annotations
import operator as _oracle

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_arithmetic_ops_match_oracle(monkeypatch):
    env = run("""
import operator
r = [operator.add(2, 3), operator.sub(5, 2), operator.mul(3, 4),
     operator.truediv(7, 2), operator.floordiv(7, 2), operator.mod(7, 2),
     operator.pow(2, 10), operator.neg(5), operator.pos(-5), operator.abs(-7)]
""", monkeypatch)
    assert env["r"] == [
        _oracle.add(2, 3), _oracle.sub(5, 2), _oracle.mul(3, 4),
        _oracle.truediv(7, 2), _oracle.floordiv(7, 2), _oracle.mod(7, 2),
        _oracle.pow(2, 10), _oracle.neg(5), _oracle.pos(-5), _oracle.abs(-7),
    ]


def test_abs_does_not_infinitely_recurse(monkeypatch):
    # abs() inside operator.el must call the global builtin, not itself.
    env = run("import operator\nr = operator.abs(-123)\n", monkeypatch)
    assert env["r"] == 123


def test_comparison_ops_match_oracle(monkeypatch):
    env = run("""
import operator
r = [operator.eq(1, 1), operator.ne(1, 2), operator.lt(1, 2),
     operator.le(2, 2), operator.gt(3, 2), operator.ge(2, 2)]
""", monkeypatch)
    assert env["r"] == [
        _oracle.eq(1, 1), _oracle.ne(1, 2), _oracle.lt(1, 2),
        _oracle.le(2, 2), _oracle.gt(3, 2), _oracle.ge(2, 2),
    ] == [True, True, True, True, True, True]


def test_bitwise_and_logical_ops_match_oracle(monkeypatch):
    env = run("""
import operator
r = [operator.and_(6, 3), operator.or_(4, 1), operator.xor(5, 3),
     operator.not_(true), operator.truth(1), operator.truth(0)]
""", monkeypatch)
    assert env["r"] == [
        _oracle.and_(6, 3), _oracle.or_(4, 1), _oracle.xor(5, 3),
        _oracle.not_(True), _oracle.truth(1), _oracle.truth(0),
    ]


def test_identity_and_container_ops_match_oracle(monkeypatch):
    env = run("""
import operator
a = [1, 2]
b = a
c = [1, 2]
r = [operator.is_(a, b), operator.is_not(a, c), operator.contains([1, 2, 3], 2),
     operator.concat([1, 2], [3, 4])]
""", monkeypatch)
    a = [1, 2]
    b = a
    c = [1, 2]
    assert env["r"] == [
        _oracle.is_(a, b), _oracle.is_not(a, c), _oracle.contains([1, 2, 3], 2),
        _oracle.concat([1, 2], [3, 4]),
    ]


def test_item_ops_match_oracle(monkeypatch):
    env = run("""
import operator
d = {"a": 1}
r1 = operator.getitem(d, "a")
operator.setitem(d, "b", 2)
operator.delitem(d, "a")
r = [r1, d]
""", monkeypatch)
    oracle_d = {"a": 1}
    r1 = _oracle.getitem(oracle_d, "a")
    _oracle.setitem(oracle_d, "b", 2)
    _oracle.delitem(oracle_d, "a")
    assert env["r"] == [r1, oracle_d]


def test_itemgetter_single_and_multi_match_oracle(monkeypatch):
    env = run("""
import operator
f1 = operator.itemgetter(1)
f2 = operator.itemgetter(0, 2)
data = [10, 20, 30]
r = [f1(data), f2(data)]
""", monkeypatch)
    data = [10, 20, 30]
    assert env["r"] == [_oracle.itemgetter(1)(data), _oracle.itemgetter(0, 2)(data)]


def test_attrgetter_single_and_multi(monkeypatch):
    env = run("""
import operator
class P:
    def __init__(x, y):
        self.x = x
        self.y = y
p = P(1, 2)
f1 = operator.attrgetter("x")
f2 = operator.attrgetter("x", "y")
r = [f1(p), f2(p)]
""", monkeypatch)
    assert env["r"] == [1, (1, 2)]


def test_used_as_sort_key_and_reduce_callback(monkeypatch):
    env = run("""
import operator
import functools
r = [sorted([3, 1, 2], key=operator.neg), functools.reduce(operator.add, [1, 2, 3], 0)]
""", monkeypatch)
    assert env["r"] == [sorted([3, 1, 2], key=_oracle.neg), 6]


def test_index_rejects_non_index_objects(monkeypatch):
    # Real operator.index() only accepts objects with __index__; it
    # must not coerce floats/strings via int().
    env = run("""
import operator
r1 = null
r2 = null
try:
    r1 = operator.index(1.5)
except TypeError:
    r1 = "TypeError"
try:
    r2 = operator.index("5")
except TypeError:
    r2 = "TypeError"
ok = operator.index(5)
""", monkeypatch)
    assert env["r1"] == "TypeError"
    assert env["r2"] == "TypeError"
    assert env["ok"] == 5


def test_iconcat_mutates_list_in_place(monkeypatch):
    # Real operator.iconcat performs a += b, mutating a list rather
    # than creating a new one.
    env = run("""
import operator
a = [1]
b = operator.iconcat(a, [2])
same = a is b
la = len(a)
""", monkeypatch)
    assert env["same"] is True
    assert env["la"] == 2
