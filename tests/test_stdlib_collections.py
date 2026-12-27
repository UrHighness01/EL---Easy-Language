"""Tests for collections stdlib module."""
from __future__ import annotations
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


def test_counter_basic():
    env = run("""
import collections
c = collections.Counter([1, 1, 2, 3, 3, 3])
cnt3 = c[3]
cnt1 = c[1]
cnt2 = c[2]
""")
    assert env["cnt3"] == 3
    assert env["cnt1"] == 2
    assert env["cnt2"] == 1


def test_counter_most_common():
    env = run("""
import collections
c = collections.Counter([1, 1, 2, 3, 3, 3])
mc = c.most_common(2)
top = mc[0][0]
""")
    assert env["top"] == 3


def test_counter_update():
    env = run("""
import collections
c = collections.Counter([1, 2])
c.update([1, 1])
cnt = c[1]
""")
    assert env["cnt"] == 3


def test_counter_clear():
    env = run("""
import collections
c = collections.Counter([1, 1, 2])
c.clear()
length = len(c)
""")
    assert env["length"] == 0


def test_counter_copy_is_independent():
    env = run("""
import collections
c = collections.Counter([1, 1, 2])
c2 = c.copy()
c2[1] = 99
orig = c[1]
copied = c2[1]
""")
    assert env["orig"] == 2
    assert env["copied"] == 99


def test_counter_pop():
    env = run("""
import collections
c = collections.Counter([1, 1, 2])
popped = c.pop(1)
missing_default = c.pop(5, 0)
has_one = 1 in c
""")
    assert env["popped"] == 2
    assert env["missing_default"] == 0
    assert env["has_one"] is False


def test_counter_pop_missing_raises():
    import pytest
    with pytest.raises(Exception):
        run("""
import collections
c = collections.Counter([1])
c.pop(99)
""")


def test_counter_setdefault():
    env = run("""
import collections
c = collections.Counter([1])
existing = c.setdefault(1, 100)
created = c.setdefault(2, 7)
val2 = c[2]
""")
    assert env["existing"] == 1
    assert env["created"] == 7
    assert env["val2"] == 7


def test_counter_popitem():
    env = run("""
import collections
c = collections.Counter()
c[1] = 1
c[2] = 2
key, value = c.popitem()
remaining = len(c)
""")
    assert env["key"] == 2
    assert env["value"] == 2
    assert env["remaining"] == 1


def test_defaultdict_list():
    env = run("""
import collections
dd = collections.defaultdict(list)
dd['a'].append(1)
dd['a'].append(2)
dd['b'].append(99)
vals_a = dd['a']
vals_b = dd['b']
""")
    assert env["vals_a"] == [1, 2]
    assert env["vals_b"] == [99]


def test_defaultdict_int():
    env = run("""
import collections
dd = collections.defaultdict(int)
dd['x'] = dd['x'] + 5
dd['x'] = dd['x'] + 3
v = dd['x']
""")
    assert env["v"] == 8


def test_deque_basic():
    env = run("""
import collections
dq = collections.deque([1, 2, 3])
dq.append(4)
dq.appendleft(0)
sz = len(dq)
""")
    assert env["sz"] == 5


def test_deque_popleft():
    env = run("""
import collections
dq = collections.deque([10, 20, 30])
first = dq.popleft()
""")
    assert env["first"] == 10


def test_deque_maxlen():
    env = run("""
import collections
dq = collections.deque([1, 2, 3], 3)
dq.append(4)
sz = len(dq)
""")
    assert env["sz"] == 3


def test_ordered_dict():
    env = run("""
import collections
od = collections.OrderedDict()
od['a'] = 1
od['b'] = 2
v = od['a']
""")
    assert env["v"] == 1


def test_defaultdict_with_el_lambda_factory(monkeypatch):
    # Regression test: defaultdict(lambda: ...) passed the EL Function
    # straight to Python's collections.defaultdict, which calls it
    # natively when a key is missing - crashing on the calling
    # convention. Forces the FFI-backed collections.py (conftest.py
    # otherwise defaults EL_PURE_STDLIB=1, which resolves to the pure
    # collections.el that already handles EL callables natively).
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    env = run("""
from collections import defaultdict
d = defaultdict(lambda: [1])
d["a"].append(2)
r = dict(d)
""")
    assert env["r"] == {"a": [1, 2]}


def test_deque_preserves_elinstance_identity(monkeypatch):
    """Regression test: deque()/Counter()/OrderedDict()'s generic FFI
    argument conversion flattened any ELInstance in the initial
    iterable/args into a plain dict of its fields, so a custom
    __repr__/__eq__/__hash__ was never reachable once the object
    landed inside the real container - Counter specifically crashed
    outright with "unhashable type: 'dict'" for any class defining
    __hash__.
    """
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    env = run("""
import collections

class Pt:
    def __init__(x):
        self.x = x

d = collections.deque([Pt(1), Pt(2)])
cls_names = [type(x).__name__ for x in d]
""")
    assert env["cls_names"] == ["Pt", "Pt"]


def test_counter_with_custom_hashable_class(monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    env = run("""
import collections

class Pt:
    def __init__(x):
        self.x = x
    def __eq__(other):
        return isinstance(other, Pt) and self.x == other.x
    def __hash__():
        return hash(self.x)

c = collections.Counter([Pt(1), Pt(1), Pt(2)])
r = c[Pt(1)]
"""
)
    assert env["r"] == 2


def test_ordereddict_construction_from_elinstance_values(monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    env = run("""
import collections

class Pt:
    def __init__(x):
        self.x = x

od = collections.OrderedDict([("a", Pt(1))])
cls_name = type(od["a"]).__name__
"""
)
    assert env["cls_name"] == "Pt"
