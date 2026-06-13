"""Tests for collections_extra module (Counter, defaultdict, OrderedDict, deque, namedtuple)."""
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run_code(code):
    """Helper to run EL code and return environment."""
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()

    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ============================================================================
# COUNTER TESTS
# ============================================================================

class TestCounter:
    """Tests for Counter functionality."""

    def test_counter_empty(self):
        """Test creating empty counter."""
        code = """
import collections_extra

c = collections_extra.Counter()
result = c
"""
        env = run_code(code)
        assert env["result"] == {}

    def test_counter_from_list(self):
        """Test creating counter from list."""
        code = """
import collections_extra

c = collections_extra.Counter(["a", "b", "a", "c", "b", "a"])
result = c
"""
        env = run_code(code)
        assert env["result"] == {"a": 3, "b": 2, "c": 1}

    def test_counter_from_string(self):
        """Test creating counter from string."""
        code = """
import collections_extra

c = collections_extra.Counter("abbccc")
result = c
"""
        env = run_code(code)
        assert env["result"] == {"a": 1, "b": 2, "c": 3}

    def test_counter_most_common_all(self):
        """Test most_common without limit."""
        code = """
import collections_extra

c = collections_extra.Counter(["a", "a", "b", "c", "c", "c"])
result = collections_extra.counter_most_common(c)
"""
        env = run_code(code)
        assert env["result"] == [("c", 3), ("a", 2), ("b", 1)]

    def test_counter_most_common_n(self):
        """Test most_common with limit."""
        code = """
import collections_extra

c = collections_extra.Counter(["a", "a", "b", "c", "c", "c", "d"])
result = collections_extra.counter_most_common(c, 2)
"""
        env = run_code(code)
        assert env["result"] == [("c", 3), ("a", 2)]

    def test_counter_update(self):
        """Test updating counter with new elements."""
        code = """
import collections_extra

c = collections_extra.Counter(["a", "b"])
collections_extra.counter_update(c, ["a", "c", "c"])
result = c
"""
        env = run_code(code)
        assert env["result"] == {"a": 2, "b": 1, "c": 2}

    def test_counter_subtract(self):
        """Test subtracting counts."""
        code = """
import collections_extra

c = collections_extra.Counter(["a", "a", "b"])
collections_extra.counter_subtract(c, ["a", "c"])
result = c
"""
        env = run_code(code)
        assert env["result"] == {"a": 1, "b": 1, "c": -1}

    def test_counter_total(self):
        """Test total of all counts."""
        code = """
import collections_extra

c = collections_extra.Counter(["a", "a", "b", "c"])
result = collections_extra.counter_total(c)
"""
        env = run_code(code)
        assert env["result"] == 4

    def test_counter_total_after_subtract(self):
        """Test total after subtracting (with negatives)."""
        code = """
import collections_extra

c = collections_extra.Counter(["a", "a", "b"])
collections_extra.counter_subtract(c, ["a", "a", "c"])
result = collections_extra.counter_total(c)
"""
        env = run_code(code)
        assert env["result"] == 0  # 0 + 1 + (-1) = 0


# ============================================================================
# DEFAULTDICT TESTS
# ============================================================================

class TestDefaultdict:
    """Tests for defaultdict functionality."""

    def test_defaultdict_int(self):
        """Test defaultdict with int factory."""
        code = """
import collections_extra

def zero_factory():
    return 0

dd = collections_extra.defaultdict(zero_factory)
value = collections_extra.defaultdict_get(dd, "missing")
result = value
"""
        env = run_code(code)
        assert env["result"] == 0

    def test_defaultdict_list(self):
        """Test defaultdict with list factory."""
        code = """
import collections_extra

def list_factory():
    return []

dd = collections_extra.defaultdict(list_factory)
value = collections_extra.defaultdict_get(dd, "missing")
result = value
"""
        env = run_code(code)
        assert env["result"] == []

    def test_defaultdict_existing_key(self):
        """Test getting existing key."""
        code = """
import collections_extra

def zero_factory():
    return 0

dd = collections_extra.defaultdict(zero_factory)
collections_extra.defaultdict_set(dd, "key", 42)
result = collections_extra.defaultdict_get(dd, "key")
"""
        env = run_code(code)
        assert env["result"] == 42

    def test_defaultdict_grouping(self):
        """Test using defaultdict for grouping."""
        code = """
import collections_extra

def list_factory():
    return []

dd = collections_extra.defaultdict(list_factory)
items = [("a", 1), ("b", 2), ("a", 3)]

i = 0
while i < len(items):
    key = items[i][0]
    value = items[i][1]
    group = collections_extra.defaultdict_get(dd, key)
    group = group + [value]
    collections_extra.defaultdict_set(dd, key, group)
    i = i + 1

result = collections_extra.defaultdict_dict(dd)
"""
        env = run_code(code)
        assert env["result"] == {"a": [1, 3], "b": [2]}


# ============================================================================
# ORDEREDDICT TESTS
# ============================================================================

class TestOrderedDict:
    """Tests for OrderedDict functionality."""

    def test_ordereddict_empty(self):
        """Test creating empty OrderedDict."""
        code = """
import collections_extra

od = collections_extra.OrderedDict()
result = collections_extra.ordereddict_keys(od)
"""
        env = run_code(code)
        assert env["result"] == []

    def test_ordereddict_from_items(self):
        """Test creating OrderedDict from items."""
        code = """
import collections_extra

od = collections_extra.OrderedDict([("b", 2), ("a", 1), ("c", 3)])
result = collections_extra.ordereddict_keys(od)
"""
        env = run_code(code)
        assert env["result"] == ["b", "a", "c"]

    def test_ordereddict_set_order(self):
        """Test insertion order is preserved."""
        code = """
import collections_extra

od = collections_extra.OrderedDict()
collections_extra.ordereddict_set(od, "z", 26)
collections_extra.ordereddict_set(od, "a", 1)
collections_extra.ordereddict_set(od, "m", 13)
result = collections_extra.ordereddict_keys(od)
"""
        env = run_code(code)
        assert env["result"] == ["z", "a", "m"]

    def test_ordereddict_values(self):
        """Test getting values in order."""
        code = """
import collections_extra

od = collections_extra.OrderedDict([("b", 2), ("a", 1)])
result = collections_extra.ordereddict_values(od)
"""
        env = run_code(code)
        assert env["result"] == [2, 1]

    def test_ordereddict_items(self):
        """Test getting items in order."""
        code = """
import collections_extra

od = collections_extra.OrderedDict([("b", 2), ("a", 1)])
result = collections_extra.ordereddict_items(od)
"""
        env = run_code(code)
        assert env["result"] == [("b", 2), ("a", 1)]

    def test_ordereddict_get(self):
        """Test getting values."""
        code = """
import collections_extra

od = collections_extra.OrderedDict([("a", 1)])
result = collections_extra.ordereddict_get(od, "a")
"""
        env = run_code(code)
        assert env["result"] == 1

    def test_ordereddict_get_default(self):
        """Test getting with default."""
        code = """
import collections_extra

od = collections_extra.OrderedDict()
result = collections_extra.ordereddict_get(od, "missing", 99)
"""
        env = run_code(code)
        assert env["result"] == 99

    def test_ordereddict_popitem_last(self):
        """Test popitem from end (LIFO)."""
        code = """
import collections_extra

od = collections_extra.OrderedDict([("a", 1), ("b", 2), ("c", 3)])
item = collections_extra.ordereddict_popitem(od)
remaining = collections_extra.ordereddict_keys(od)
result = (item, remaining)
"""
        env = run_code(code)
        assert env["result"] == (["c", 3], ["a", "b"])

    def test_ordereddict_popitem_first(self):
        """Test popitem from beginning (FIFO)."""
        code = """
import collections_extra

od = collections_extra.OrderedDict([("a", 1), ("b", 2), ("c", 3)])
item = collections_extra.ordereddict_popitem(od, false)
remaining = collections_extra.ordereddict_keys(od)
result = (item, remaining)
"""
        env = run_code(code)
        assert env["result"] == (["a", 1], ["b", "c"])


# ============================================================================
# DEQUE TESTS
# ============================================================================

class TestDeque:
    """Tests for deque functionality."""

    def test_deque_empty(self):
        """Test creating empty deque."""
        code = """
import collections_extra

dq = collections_extra.deque()
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == []

    def test_deque_from_list(self):
        """Test creating deque from list."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3])
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [1, 2, 3]

    def test_deque_append(self):
        """Test appending to right."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2])
collections_extra.deque_append(dq, 3)
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [1, 2, 3]

    def test_deque_appendleft(self):
        """Test appending to left."""
        code = """
import collections_extra

dq = collections_extra.deque([2, 3])
collections_extra.deque_appendleft(dq, 1)
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [1, 2, 3]

    def test_deque_pop(self):
        """Test popping from right."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3])
item = collections_extra.deque_pop(dq)
remaining = collections_extra.deque_list(dq)
result = (item, remaining)
"""
        env = run_code(code)
        assert env["result"] == (3, [1, 2])

    def test_deque_popleft(self):
        """Test popping from left."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3])
item = collections_extra.deque_popleft(dq)
remaining = collections_extra.deque_list(dq)
result = (item, remaining)
"""
        env = run_code(code)
        assert env["result"] == (1, [2, 3])

    def test_deque_maxlen(self):
        """Test deque with max length."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3, 4, 5], maxlen=3)
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [3, 4, 5]

    def test_deque_maxlen_append(self):
        """Test appending to full deque."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3], maxlen=3)
collections_extra.deque_append(dq, 4)
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [2, 3, 4]

    def test_deque_maxlen_appendleft(self):
        """Test prepending to full deque."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3], maxlen=3)
collections_extra.deque_appendleft(dq, 0)
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [0, 1, 2]

    def test_deque_extend(self):
        """Test extending right."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2])
collections_extra.deque_extend(dq, [3, 4])
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [1, 2, 3, 4]

    def test_deque_extendleft(self):
        """Test extending left (reverses order)."""
        code = """
import collections_extra

dq = collections_extra.deque([3, 4])
collections_extra.deque_extendleft(dq, [1, 2])
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [2, 1, 3, 4]

    def test_deque_rotate_right(self):
        """Test rotating right."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3, 4])
collections_extra.deque_rotate(dq, 1)
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [4, 1, 2, 3]

    def test_deque_rotate_left(self):
        """Test rotating left."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3, 4])
collections_extra.deque_rotate(dq, -1)
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [2, 3, 4, 1]

    def test_deque_rotate_multiple(self):
        """Test rotating multiple steps."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3, 4, 5])
collections_extra.deque_rotate(dq, 2)
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == [4, 5, 1, 2, 3]

    def test_deque_clear(self):
        """Test clearing deque."""
        code = """
import collections_extra

dq = collections_extra.deque([1, 2, 3])
collections_extra.deque_clear(dq)
result = collections_extra.deque_list(dq)
"""
        env = run_code(code)
        assert env["result"] == []


# ============================================================================
# NAMEDTUPLE TESTS
# ============================================================================

class TestNamedtuple:
    """Tests for namedtuple functionality."""

    def test_namedtuple_create_list(self):
        """Test creating namedtuple with list of fields."""
        code = """
import collections_extra

Point = collections_extra.namedtuple("Point", ["x", "y"])
p = collections_extra.namedtuple_make(Point, [3, 4])
result = (collections_extra.namedtuple_get(p, "x"), collections_extra.namedtuple_get(p, "y"))
"""
        env = run_code(code)
        assert env["result"] == (3, 4)

    def test_namedtuple_create_string(self):
        """Test creating namedtuple with string of fields."""
        code = """
import collections_extra

Point = collections_extra.namedtuple("Point", "x y")
p = collections_extra.namedtuple_make(Point, [10, 20])
result = (collections_extra.namedtuple_get(p, "x"), collections_extra.namedtuple_get(p, "y"))
"""
        env = run_code(code)
        assert env["result"] == (10, 20)

    def test_namedtuple_asdict(self):
        """Test converting to dict."""
        code = """
import collections_extra

Point = collections_extra.namedtuple("Point", ["x", "y"])
p = collections_extra.namedtuple_make(Point, [3, 4])
result = collections_extra.namedtuple_asdict(p)
"""
        env = run_code(code)
        assert env["result"] == {"x": 3, "y": 4}

    def test_namedtuple_astuple(self):
        """Test converting to list (EL doesn't have tuple builtin)."""
        code = """
import collections_extra

Point = collections_extra.namedtuple("Point", ["x", "y"])
p = collections_extra.namedtuple_make(Point, [3, 4])
result = collections_extra.namedtuple_astuple(p)
"""
        env = run_code(code)
        assert env["result"] == [3, 4]

    def test_namedtuple_fields(self):
        """Test getting field names."""
        code = """
import collections_extra

Person = collections_extra.namedtuple("Person", ["name", "age", "city"])
p = collections_extra.namedtuple_make(Person, ["Alice", 30, "NYC"])
result = collections_extra.namedtuple_fields(p)
"""
        env = run_code(code)
        assert env["result"] == ["name", "age", "city"]

    def test_namedtuple_three_fields(self):
        """Test namedtuple with multiple fields."""
        code = """
import collections_extra

Person = collections_extra.namedtuple("Person", ["name", "age", "city"])
p = collections_extra.namedtuple_make(Person, ["Bob", 25, "LA"])
result = {"name": collections_extra.namedtuple_get(p, "name"), "age": collections_extra.namedtuple_get(p, "age"), "city": collections_extra.namedtuple_get(p, "city")}
"""
        env = run_code(code)
        assert env["result"] == {"name": "Bob", "age": 25, "city": "LA"}
