"""Tests for pure EL collections module (collections.el) - verified against
Python's real collections module (oracle) where applicable."""
from __future__ import annotations
import collections as _oracle

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_counter_basic_counts_match_oracle(monkeypatch):
    data = [1, 1, 2, 3, 3, 3]
    env = run(f"""
import collections
c = collections.Counter({data})
r = [c[1], c[2], c[3], c[99]]
""", monkeypatch)
    oracle = _oracle.Counter(data)
    assert env["r"] == [oracle[1], oracle[2], oracle[3], oracle[99]] == [2, 1, 3, 0]


def test_counter_most_common_matches_oracle(monkeypatch):
    data = [1, 1, 2, 3, 3, 3]
    env = run(f"""
import collections
c = collections.Counter({data})
r = c.most_common(2)
""", monkeypatch)
    assert env["r"] == _oracle.Counter(data).most_common(2) == [(3, 3), (1, 2)]


def test_counter_update_and_total(monkeypatch):
    env = run("""
import collections
c = collections.Counter([1, 2])
c.update([1, 1])
r = [c[1], c.total()]
""", monkeypatch)
    oracle = _oracle.Counter([1, 2])
    oracle.update([1, 1])
    assert env["r"] == [oracle[1], sum(oracle.values())] == [3, 4]


def test_counter_kwargs_construction(monkeypatch):
    env = run('import collections\nc = collections.Counter(a=1, b=2, c=3)\nr = c["a"] + c["b"] + c["c"]\n', monkeypatch)
    assert env["r"] == 6


def test_counter_keys_values_items(monkeypatch):
    env = run("""
import collections
c = collections.Counter(["a", "b", "a"])
r = [sorted(c.keys()), sorted(c.values()), sorted(c.items())]
""", monkeypatch)
    oracle = _oracle.Counter(["a", "b", "a"])
    assert env["r"] == [sorted(oracle.keys()), sorted(oracle.values()), sorted(oracle.items())]


def test_counter_update_subtract_with_counter_argument_merges_counts(monkeypatch):
    """Counter.update()/subtract() previously only handled a plain
    iterable (incrementing/decrementing by 1 per element) - passing
    another Counter or dict iterated just its keys via __iter__,
    losing the actual counts entirely (e.g. Counter(a=3).update(
    Counter(a=2)) added 1 for 'a' instead of 2).
    """
    env = run("""
import collections
c1 = collections.Counter(a=3, b=1)
c1.update(collections.Counter(a=2, c=5))
r_update = [c1["a"], c1["b"], c1["c"]]

c2 = collections.Counter(a=5)
c2.subtract(collections.Counter(a=2))
r_subtract = c2["a"]

c3 = collections.Counter(a=3)
c3.update({"a": 1, "b": 2})
r_dict_update = [c3["a"], c3["b"]]
""", monkeypatch)
    assert env["r_update"] == [5, 1, 5]
    assert env["r_subtract"] == 3
    assert env["r_dict_update"] == [4, 2]


def test_counter_arithmetic_operators(monkeypatch):
    """Counter + / - / & / | and unary +/- were missing entirely
    ("unsupported operand type(s) for +: 'Counter' and 'Counter'")."""
    env = run("""
import collections
c1 = collections.Counter(a=3, b=1)
c2 = collections.Counter(a=1, b=2)
r_add = dict((collections.Counter(a=3, b=1) + collections.Counter(a=1, b=2)).items())
r_sub = dict((c1 - c2).items())
r_and = dict((c1 & c2).items())
r_or = dict((c1 | c2).items())
r_pos = dict((+collections.Counter(a=3, b=-1)).items())
r_neg = dict((-collections.Counter(a=-1, b=2)).items())
""", monkeypatch)
    assert env["r_add"] == {"a": 4, "b": 3}
    assert env["r_sub"] == {"a": 2}
    assert env["r_and"] == {"a": 1, "b": 1}
    assert env["r_or"] == {"a": 3, "b": 2}
    assert env["r_pos"] == {"a": 3}
    assert env["r_neg"] == {"a": 1}


def test_counter_elements(monkeypatch):
    """Counter.elements() was missing entirely."""
    env = run("""
import collections
c = collections.Counter(a=3, b=1, z=0)
r = sorted(c.elements())
""", monkeypatch)
    assert env["r"] == ["a", "a", "a", "b"]


def test_deque_remove_reverse_index(monkeypatch):
    """deque.remove()/reverse()/index() were missing entirely."""
    env = run("""
import collections
d = collections.deque([1, 2, 3, 4, 5])
d.remove(3)
r_after_remove = list(d)
d.reverse()
r_after_reverse = list(d)
r_index = d.index(5)
""", monkeypatch)
    assert env["r_after_remove"] == [1, 2, 4, 5]
    assert env["r_after_reverse"] == [5, 4, 2, 1]
    assert env["r_index"] == 0


def test_defaultdict_list_auto_creates(monkeypatch):
    env = run("""
import collections
dd = collections.defaultdict(list)
dd["a"].append(1)
dd["a"].append(2)
dd["b"].append(99)
r = [dd["a"], dd["b"]]
""", monkeypatch)
    assert env["r"] == [[1, 2], [99]]


def test_defaultdict_int(monkeypatch):
    env = run("""
import collections
dd = collections.defaultdict(int)
dd["x"] = dd["x"] + 5
dd["x"] = dd["x"] + 3
r = dd["x"]
""", monkeypatch)
    assert env["r"] == 8


def test_defaultdict_missing_key_without_factory_raises(monkeypatch):
    env = run("""
import collections
dd = collections.defaultdict()
caught = false
try:
    x = dd["missing"]
except KeyError:
    caught = true
r = caught
""", monkeypatch)
    assert env["r"] is True


def test_ordered_dict_basic(monkeypatch):
    env = run("""
import collections
od = collections.OrderedDict()
od["a"] = 1
od["b"] = 2
r = [od["a"], list(od.keys())]
""", monkeypatch)
    assert env["r"] == [1, ["a", "b"]]


def test_ordered_dict_move_to_end(monkeypatch):
    """OrderedDict.move_to_end() was missing entirely ("Attribute
    'move_to_end' not found")."""
    env = run("""
import collections
od = collections.OrderedDict()
od["a"] = 1
od["b"] = 2
od["c"] = 3
od.move_to_end("a")
r_last = list(od.keys())
od.move_to_end("c", last=false)
r_first = list(od.keys())
""", monkeypatch)
    assert env["r_last"] == ["b", "c", "a"]
    assert env["r_first"] == ["c", "b", "a"]


def test_ordered_dict_popitem(monkeypatch):
    env = run("""
import collections
od = collections.OrderedDict()
od["a"] = 1
od["b"] = 2
od["c"] = 3
r_last = od.popitem()
r_first = od.popitem(last=false)
""", monkeypatch)
    assert env["r_last"] == ("c", 3)
    assert env["r_first"] == ("a", 1)


def test_ordered_dict_clear_copy_update_setdefault(monkeypatch):
    """OrderedDict was missing clear/copy/update/setdefault entirely
    (AttributeError), unlike real Python's OrderedDict which has the
    full dict API."""
    env = run("""
import collections
od = collections.OrderedDict()
od["a"] = 1
od["b"] = 2

od2 = od.copy()
od2["c"] = 3
r_copy_independent = [list(od.keys()), list(od2.keys())]

r_setdefault_existing = od.setdefault("a", 99)
r_setdefault_new = od.setdefault("z", 5)
r_after_setdefault = [od["a"], od["z"]]

od.update({"a": 10, "w": 20})
od.update([("x", 30)], y=40)
r_after_update = [od["a"], od["w"], od["x"], od["y"]]

od.clear()
r_after_clear = [len(od), list(od.keys())]
""", monkeypatch)
    assert env["r_copy_independent"] == [["a", "b"], ["a", "b", "c"]]
    assert env["r_setdefault_existing"] == 1
    assert env["r_setdefault_new"] == 5
    assert env["r_after_setdefault"] == [1, 5]
    assert env["r_after_update"] == [10, 20, 30, 40]
    assert env["r_after_clear"] == [0, []]


def test_deque_append_appendleft_pop_popleft(monkeypatch):
    env = run("""
import collections
dq = collections.deque([1, 2, 3])
dq.append(4)
dq.appendleft(0)
r = [dq.pop(), dq.popleft(), list(dq)]
""", monkeypatch)
    oracle = _oracle.deque([1, 2, 3])
    oracle.append(4)
    oracle.appendleft(0)
    a = oracle.pop()
    b = oracle.popleft()
    assert env["r"] == [a, b, list(oracle)] == [4, 0, [1, 2, 3]]


def test_deque_maxlen_matches_oracle(monkeypatch):
    env = run("""
import collections
dq = collections.deque([1, 2, 3], 3)
dq.append(4)
r = list(dq)
""", monkeypatch)
    oracle = _oracle.deque([1, 2, 3], 3)
    oracle.append(4)
    assert env["r"] == list(oracle) == [2, 3, 4]


def test_deque_rotate_matches_oracle(monkeypatch):
    env = run("""
import collections
dq = collections.deque([1, 2, 3, 4, 5])
dq.rotate(2)
r = list(dq)
""", monkeypatch)
    oracle = _oracle.deque([1, 2, 3, 4, 5])
    oracle.rotate(2)
    assert env["r"] == list(oracle)


def test_deque_indexing_len_contains(monkeypatch):
    env = run("""
import collections
dq = collections.deque([1, 2, 3])
r = [dq[0], dq[2], len(dq), 2 in dq]
""", monkeypatch)
    assert env["r"] == [1, 3, 3, True]


def test_namedtuple_attribute_access(monkeypatch):
    env = run("""
import collections
Point = collections.namedtuple("Point", ["x", "y"])
p = Point(1, 2)
rx = p.x
ry = p.y
""", monkeypatch)
    assert env['rx'] == 1
    assert env['ry'] == 2


def test_namedtuple_repr(monkeypatch):
    env = run("""
import collections
Point = collections.namedtuple("Point", ["x", "y"])
p = Point(1, 2)
r = str(p)
""", monkeypatch)
    assert env['r'] == "Point(x=1, y=2)"


def test_namedtuple_unpacking_and_indexing(monkeypatch):
    env = run("""
import collections
Point = collections.namedtuple("Point", ["x", "y"])
p = Point(1, 2)
x, y = p
r0 = p[0]
r1 = p[1]
""", monkeypatch)
    assert env['x'] == 1
    assert env['y'] == 2
    assert env['r0'] == 1
    assert env['r1'] == 2


def test_namedtuple_equality(monkeypatch):
    env = run("""
import collections
Point = collections.namedtuple("Point", ["x", "y"])
r_eq = (Point(1, 2) == Point(1, 2))
r_neq = (Point(1, 2) == Point(1, 3))
""", monkeypatch)
    assert env['r_eq'] is True
    assert env['r_neq'] is False


def test_namedtuple_field_names_from_string(monkeypatch):
    env = run("""
import collections
Point = collections.namedtuple("Point", "x y")
p = Point(3, 4)
rx = p.x
ry = p.y
""", monkeypatch)
    assert env['rx'] == 3
    assert env['ry'] == 4


def test_namedtuple_keyword_construction(monkeypatch):
    env = run("""
import collections
Point = collections.namedtuple("Point", ["x", "y"])
p = Point(x=5, y=6)
rx = p.x
ry = p.y
""", monkeypatch)
    assert env['rx'] == 5
    assert env['ry'] == 6


def test_namedtuple_replace(monkeypatch):
    """namedtuple._replace() was missing entirely ("Attribute
    '_replace' not found")."""
    env = run("""
import collections
Point = collections.namedtuple("Point", ["x", "y"])
p = Point(1, 2)
p2 = p._replace(x=10)
r_new = [p2.x, p2.y]
r_unchanged = [p.x, p.y]
""", monkeypatch)
    assert env['r_new'] == [10, 2]
    assert env['r_unchanged'] == [1, 2]


def test_namedtuple_replace_unknown_field_raises(monkeypatch):
    env = run("""
import collections
Point = collections.namedtuple("Point", ["x", "y"])
p = Point(1, 2)
caught = false
try:
    p._replace(z=10)
except ValueError:
    caught = true
""", monkeypatch)
    assert env['caught'] is True


def test_deque_repr_includes_maxlen(monkeypatch):
    """deque's repr previously omitted the ", maxlen=N)" suffix real
    Python includes when a deque was constructed with one."""
    env = run("""
import collections
dq = collections.deque([1, 2, 3], 3)
r_with_maxlen = repr(dq)
dq2 = collections.deque([1, 2, 3])
r_without_maxlen = repr(dq2)
""", monkeypatch)
    assert env['r_with_maxlen'] == "deque([1, 2, 3], maxlen=3)"
    assert env['r_without_maxlen'] == "deque([1, 2, 3])"
