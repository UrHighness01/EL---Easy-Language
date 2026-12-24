"""Tests for iter() / next() protocol and __iter__ / __next__ dispatch."""
from __future__ import annotations
import pytest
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


def run_expr(expr: str):
    return run(f"__result__ = {expr}")["__result__"]


# ── iter() on built-in iterables ─────────────────────────────────────────────

def test_iter_list():
    env = run("""
it = iter([10, 20, 30])
a = next(it)
b = next(it)
c = next(it)
""")
    assert env["a"] == 10
    assert env["b"] == 20
    assert env["c"] == 30


def test_iter_string():
    env = run("""
it = iter('abc')
a = next(it)
b = next(it)
""")
    assert env["a"] == "a"
    assert env["b"] == "b"


def test_next_default():
    """next(it, default) returns default when exhausted."""
    env = run("""
it = iter([1])
a = next(it)
b = next(it, 99)
""")
    assert env["a"] == 1
    assert env["b"] == 99


def test_next_stopiteration():
    """next() raises StopIteration when exhausted (catchable)."""
    env = run("""
it = iter([])
caught = false
try:
    next(it)
except StopIteration:
    caught = true
""")
    assert env["caught"] is True


# ── Custom iterator class ─────────────────────────────────────────────────────

def test_custom_iter_class():
    """Class implementing __iter__ + __next__ works with iter()/next()."""
    env = run("""
class Counter:
    def __init__(start, stop):
        self.current = start
        self.stop = stop
    def __iter__():
        return self
    def __next__():
        if self.current >= self.stop:
            raise StopIteration()
        val = self.current
        self.current = self.current + 1
        return val

c = Counter(0, 3)
it = iter(c)
a = next(it)
b = next(it)
c2 = next(it)
caught = false
try:
    next(it)
except StopIteration:
    caught = true
""")
    assert env["a"] == 0
    assert env["b"] == 1
    assert env["c2"] == 2
    assert env["caught"] is True


def test_for_loop_custom_iter():
    """for loop works on EL class with __iter__ / __next__."""
    env = run("""
class Range:
    def __init__(n):
        self.n = n
        self.i = 0
    def __iter__():
        return self
    def __next__():
        if self.i >= self.n:
            raise StopIteration()
        v = self.i
        self.i = self.i + 1
        return v

result = []
for x in Range(4):
    result.append(x)
""")
    assert env["result"] == [0, 1, 2, 3]


def test_iterable_separate_iterator():
    """Class returning a separate iterator object from __iter__."""
    env = run("""
class MyIter:
    def __init__(items):
        self.items = items
        self.idx = 0
    def __iter__():
        return self
    def __next__():
        if self.idx >= len(self.items):
            raise StopIteration()
        v = self.items[self.idx]
        self.idx = self.idx + 1
        return v

class MyList:
    def __init__(items):
        self.items = items
    def __iter__():
        return MyIter(self.items)

result = []
for x in MyList([7, 8, 9]):
    result.append(x)
""")
    assert env["result"] == [7, 8, 9]


def test_iter_twice():
    """iter() on list can be called independently."""
    env = run("""
lst = [1, 2]
it1 = iter(lst)
it2 = iter(lst)
a = next(it1)
b = next(it2)
c = next(it1)
""")
    assert env["a"] == 1
    assert env["b"] == 1
    assert env["c"] == 2


def test_list_comprehension_custom_iter():
    """List comprehension works on custom iterator class."""
    env = run("""
class Squares:
    def __init__(n):
        self.n = n
        self.i = 0
    def __iter__():
        return self
    def __next__():
        if self.i >= self.n:
            raise StopIteration()
        v = self.i * self.i
        self.i = self.i + 1
        return v

result = [x for x in Squares(4)]
""")
    assert env["result"] == [0, 1, 4, 9]


def test_iter_no_iter_method_raises():
    """iter() on object without __iter__ raises TypeError."""
    env = run("""
class Bare:
    def __init__():
        pass
caught = false
try:
    iter(Bare())
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_list_builtin_on_custom_iter_class():
    # list() used to only accept natively-Python-iterable values;
    # calling it with an ELInstance implementing __iter__ (which works
    # fine for `for` loops and iter()/next()) raised
    # "'ELInstance' object is not iterable" instead of dispatching
    # __iter__ the same way those already do.
    env = run("""
class Squares:
    def __init__(n):
        self.n = n
        self.i = 0
    def __iter__():
        return self
    def __next__():
        if self.i >= self.n:
            raise StopIteration()
        v = self.i * self.i
        self.i = self.i + 1
        return v

result = list(Squares(4))
""")
    assert env["result"] == [0, 1, 4, 9]


def test_list_builtin_still_works_for_plain_values():
    env = run('result = list([1, 2, 3])\nresult2 = list("abc")\nresult3 = list()')
    assert env["result"] == [1, 2, 3]
    assert env["result2"] == ["a", "b", "c"]
    assert env["result3"] == []


def test_iter_two_arg_callable_sentinel_with_el_function():
    # Regression test: iter(callable, sentinel) passed the EL Function
    # straight to Python's iter(), which calls it with Python's plain
    # calling convention - crashing with "Function.__call__() missing
    # required positional arguments".
    env = run("""
counter = [0]
def inc():
    counter[0] += 1
    return counter[0]
r = list(iter(inc, 4))
r2 = list(iter(lambda: 7, 7))
""")
    assert env["r"] == [1, 2, 3]
    assert env["r2"] == []
