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
