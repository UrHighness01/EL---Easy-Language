"""Tests for pure EL collections_extra module — Counter, defaultdict, OrderedDict, deque, namedtuple."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_counter_basic(monkeypatch):
    env = run("""
import collections_extra
c = collections_extra.Counter(['a', 'b', 'a', 'c', 'a'])
top = collections_extra.counter_most_common(c, 1)
""", monkeypatch)
    first = env["top"][0]
    assert first[0] == "a"
    assert first[1] == 3


def test_counter_total(monkeypatch):
    env = run("""
import collections_extra
c = collections_extra.Counter([1, 2, 2, 3])
t = collections_extra.counter_total(c)
""", monkeypatch)
    assert env["t"] == 4


def test_counter_update(monkeypatch):
    env = run("""
import collections_extra
c = collections_extra.Counter(['a'])
collections_extra.counter_update(c, ['a', 'b'])
mc = collections_extra.counter_most_common(c, 1)
""", monkeypatch)
    assert env["mc"][0][0] == "a"
    assert env["mc"][0][1] == 2


def test_defaultdict(monkeypatch):
    env = run("""
import collections_extra
def make_list():
    return []
dd = collections_extra.defaultdict(make_list)
collections_extra.defaultdict_set(dd, "x", [1, 2])
v = collections_extra.defaultdict_get(dd, "x")
missing = collections_extra.defaultdict_get(dd, "missing")
""", monkeypatch)
    assert env["v"] == [1, 2]
    assert env["missing"] == []


def test_ordereddict(monkeypatch):
    env = run("""
import collections_extra
od = collections_extra.OrderedDict()
collections_extra.ordereddict_set(od, "a", 1)
collections_extra.ordereddict_set(od, "b", 2)
keys = collections_extra.ordereddict_keys(od)
va = collections_extra.ordereddict_get(od, "a")
""", monkeypatch)
    assert env["keys"] == ["a", "b"]
    assert env["va"] == 1


def test_ordereddict_popitem(monkeypatch):
    env = run("""
import collections_extra
od = collections_extra.OrderedDict()
collections_extra.ordereddict_set(od, "first", 1)
collections_extra.ordereddict_set(od, "second", 2)
item = collections_extra.ordereddict_popitem(od, true)
remaining = collections_extra.ordereddict_keys(od)
""", monkeypatch)
    assert env["item"] == ["second", 2]
    assert env["remaining"] == ["first"]


def test_deque_operations(monkeypatch):
    env = run("""
import collections_extra
dq = collections_extra.deque([1, 2, 3])
collections_extra.deque_append(dq, 4)
collections_extra.deque_appendleft(dq, 0)
lst = collections_extra.deque_list(dq)
p = collections_extra.deque_pop(dq)
lp = collections_extra.deque_popleft(dq)
""", monkeypatch)
    assert env["lst"] == [0, 1, 2, 3, 4]
    assert env["p"] == 4
    assert env["lp"] == 0


def test_namedtuple(monkeypatch):
    env = run("""
import collections_extra
Point = collections_extra.namedtuple("Point", ["x", "y"])
p = collections_extra.namedtuple_make(Point, [10, 20])
px = collections_extra.namedtuple_get(p, "x")
py = collections_extra.namedtuple_get(p, "y")
fields = collections_extra.namedtuple_fields(Point)
""", monkeypatch)
    assert env["px"] == 10
    assert env["py"] == 20
    assert env["fields"] == ["x", "y"]
