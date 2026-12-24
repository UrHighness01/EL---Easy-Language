"""Regression test: several builtins (sum, min, max, sorted, map,
filter, reduce, any, all) called Python's own list()/iter() directly on
their sequence argument, which requires a real Python-level __iter__ -
an ELInstance with only an EL-level __iter__ dunder (no real Python
iterator protocol) raised "'ELInstance' object is not iterable"
instead of being iterated through EL's own dispatch (interp._to_iterable).
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


TREE_CLASS = """
class Tree:
    def __init__(val, left=null, right=null):
        self.val = val
        self.left = left
        self.right = right
    def __iter__():
        if self.left is not null:
            for v in self.left:
                yield v
        yield self.val
        if self.right is not null:
            for v in self.right:
                yield v

t = Tree(2, Tree(1), Tree(3))
"""


def test_sum_over_custom_iterable():
    interp = run_code(TREE_CLASS + "\nresult = sum(t)\n")
    assert interp.env.get("result") == 6


def test_max_min_over_custom_iterable():
    interp = run_code(TREE_CLASS + "\nr_max = max(t)\nr_min = min(t)\n")
    assert interp.env.get("r_max") == 3
    assert interp.env.get("r_min") == 1


def test_sorted_over_custom_iterable():
    interp = run_code(TREE_CLASS + "\nresult = sorted(t, reverse=true)\n")
    assert interp.env.get("result") == [3, 2, 1]


def test_map_filter_over_custom_iterable():
    interp = run_code(TREE_CLASS + """
doubled = list(map(lambda x: x * 2, t))
evens = list(filter(lambda x: x % 2 == 0, t))
""")
    assert interp.env.get("doubled") == [2, 4, 6]
    assert interp.env.get("evens") == [2]


def test_reduce_over_custom_iterable():
    interp = run_code(TREE_CLASS + """
import functools
result = functools.reduce(lambda a, b: a + b, t)
""")
    assert interp.env.get("result") == 6


def test_any_all_over_custom_iterable():
    interp = run_code(TREE_CLASS + """
r_any = any(x > 2 for x in t)
r_all = all(x > 0 for x in t)
""")
    assert interp.env.get("r_any") is True
    assert interp.env.get("r_all") is True


def test_generator_expression_over_custom_iterable():
    # Regression: generator expressions never dispatched __iter__ for a
    # custom ELInstance at all (even the first/main clause, not just a
    # second `for` clause) - every genexpr over such an object failed
    # outright with "Object is not iterable".
    interp = run_code(TREE_CLASS + """
g = (x * 10 for x in t)
result = list(g)
""")
    assert interp.env.get("result") == [10, 20, 30]


def test_comprehensions_second_clause_over_custom_iterable():
    # Regression: list/dict/set/generator comprehensions dispatched
    # __iter__ correctly for their *first* `for` clause, but an
    # additional (second) `for` clause - `[... for a in x for b in y]`
    # - still used a raw hasattr() check, so a custom-iterable second
    # clause broke even though the exact same object worked fine as
    # the first clause.
    interp = run_code(TREE_CLASS + """
pairs = [(a, b) for a in [1, 2] for b in t]
""")
    assert interp.env.get("pairs") == [(1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (2, 3)]


def test_starred_destructuring_over_custom_iterable():
    # Regression: plain destructuring (`a, b = r`) already dispatched
    # __iter__ for a custom ELInstance, but *starred* destructuring
    # (`a, b, *c = r`) used a separate code path that only accepted a
    # raw list/tuple/str, breaking on the exact same object.
    interp = run_code(TREE_CLASS + """
items = [v for v in t]
a, b, *c = t
""")
    assert interp.env.get("a") == 1
    assert interp.env.get("b") == 2
    assert interp.env.get("c") == [3]


def test_set_and_frozenset_over_custom_iterable():
    # Regression: set()/frozenset() never dispatched __iter__ for an
    # ELInstance at all (unlike list()/tuple(), which already had this
    # fix), raising "'ELInstance' object is not iterable".
    interp = run_code(TREE_CLASS + """
r_set = set(t)
r_frozenset = frozenset(t)
""")
    assert interp.env.get("r_set") == {1, 2, 3}
    assert interp.env.get("r_frozenset") == frozenset({1, 2, 3})


def test_dict_constructor_and_fromkeys():
    # Regression: `dict` was not registered as a builtin name at all -
    # only the {} literal worked, so `dict(...)`/`dict.fromkeys(...)`
    # (both common Python idioms) raised "Undefined variable 'dict'".
    interp = run_code("""
class Pair:
    def __init__(a, b):
        self.a = a
        self.b = b
    def __iter__():
        yield self.a
        yield self.b

d1 = dict([("a", 1), ("b", 2)])
d2 = dict([Pair("x", 1), Pair("y", 2)])
d3 = dict(a=1, b=2)
d4 = dict.fromkeys([1, 2, 3], 0)
""")
    assert interp.env.get("d1") == {"a": 1, "b": 2}
    assert interp.env.get("d2") == {"x": 1, "y": 2}
    assert interp.env.get("d3") == {"a": 1, "b": 2}
    assert interp.env.get("d4") == {1: 0, 2: 0, 3: 0}


def test_star_spread_call_argument_over_custom_iterable():
    # Regression: f(*x) (a star-spread call argument) never dispatched
    # __iter__ for a custom ELInstance, raising "Object after * is not
    # iterable" - the analogous spread in list/set/tuple *literals*
    # already had this fix, but the call-argument spread path didn't.
    interp = run_code(TREE_CLASS + """
def f(*args):
    return args

result = f(*t)
""")
    assert interp.env.get("result") == (1, 2, 3)


def test_enumerate_over_custom_iterable():
    # Regression: enumerate() never dispatched __iter__ (or the
    # __len__/__getitem__ fallback protocol) for a custom ELInstance,
    # raising "'ELInstance' object is not iterable".
    interp = run_code("""
class CustomRange:
    def __init__(n):
        self.n = n
    def __len__():
        return self.n
    def __getitem__(i):
        if i < 0 or i >= self.n:
            raise IndexError("out of range")
        return i * i

cr = CustomRange(4)
result = list(enumerate(cr))
""")
    assert interp.env.get("result") == [(0, 0), (1, 1), (2, 4), (3, 9)]


def test_zip_over_custom_iterable():
    interp = run_code(TREE_CLASS + """
result = list(zip(t, ["a", "b", "c"]))
""")
    assert interp.env.get("result") == [(1, "a"), (2, "b"), (3, "c")]


def test_bytes_and_bytearray_over_custom_iterable():
    # Regression: bytes()/bytearray() called Python's real list()
    # directly on their argument for the generic-iterable fallback
    # case, so a custom ELInstance (__iter__ yielding ints) raised
    # "'ELInstance' object is not iterable" instead of being converted.
    interp = run_code("""
class Bytes2:
    def __init__(data):
        self.data = data
    def __iter__():
        for b in self.data:
            yield b

b = Bytes2([65, 66, 67])
r_bytes = bytes(b)
r_bytearray = bytearray(b)
"""
    )
    assert interp.env.get("r_bytes") == b"ABC"
    assert interp.env.get("r_bytearray") == bytearray(b"ABC")


def test_dict_constructor_from_mapping_protocol_class():
    # Regression: dict(mapping_like_object) treated any non-dict,
    # non-PythonObject argument as an *iterable of (key, value) pairs*
    # - but a class implementing the mapping protocol (e.g. pure-EL
    # collections.defaultdict, whose __iter__ yields only keys like a
    # real dict) isn't one, so dict(dd) tried to unpack each bare key
    # as a 2-tuple, crashing with "string index out of range" for any
    # single-character string key.
    interp = run_code("""
from collections import defaultdict
dd = defaultdict(list)
dd["a"].append(1)
dd["a"].append(2)
dd["b"].append(3)
result = dict(dd)
""")
    assert interp.env.get("result") == {"a": [1, 2], "b": [3]}


def test_dict_constructor_from_ordereddict():
    interp = run_code("""
from collections import OrderedDict
od = OrderedDict()
od["z"] = 1
od["a"] = 2
result = dict(od)
""")
    assert interp.env.get("result") == {"z": 1, "a": 2}
