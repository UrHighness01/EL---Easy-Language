"""Tests for functools stdlib module."""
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


def test_reduce_sum():
    env = run("""
import functools
def add(a, b):
    return a + b
total = functools.reduce(add, [1, 2, 3, 4, 5])
""")
    assert env["total"] == 15


def test_reduce_with_initial():
    env = run("""
import functools
def add(a, b):
    return a + b
total = functools.reduce(add, [1, 2, 3], 100)
""")
    assert env["total"] == 106


def test_reduce_product():
    env = run("""
import functools
def mul(a, b):
    return a * b
result = functools.reduce(mul, [1, 2, 3, 4, 5])
""")
    assert env["result"] == 120


def test_partial_basic():
    env = run("""
import functools
def add(a, b):
    return a + b
add5 = functools.partial(add, 5)
r = add5(10)
""")
    assert env["r"] == 15


def test_partial_multiple_frozen():
    env = run("""
import functools
def sub(a, b, c):
    return a - b - c
sub_from_100 = functools.partial(sub, 100)
r = sub_from_100(30, 10)
""")
    # 100 - 30 - 10 = 60
    assert env["r"] == 60


def test_partial_called_twice():
    env = run("""
import functools
def add(a, b):
    return a + b
add10 = functools.partial(add, 10)
r1 = add10(1)
r2 = add10(5)
""")
    assert env["r1"] == 11
    assert env["r2"] == 15


def test_reduce_string_concat():
    env = run("""
import functools
def concat(a, b):
    return a + b
s = functools.reduce(concat, ['a', 'b', 'c', 'd'])
""")
    assert env["s"] == "abcd"


def _run_ffi_backed(code: str, monkeypatch):
    # tests/conftest.py defaults EL_PURE_STDLIB=1 for the whole session, so
    # the plain run() helper above actually exercises el/pure_stdlib/functools.el,
    # not the FFI-backed el/stdlib/functools.py these regression tests target.
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    return run(code)


def test_lru_cache_bare_decorator_recursive(monkeypatch):
    # @functools.lru_cache with no parentheses, on a recursive EL function -
    # exercises the real (FFI-backed) stdlib module, not the pure_stdlib
    # overlay. Regression test: lru_cache used to delegate straight to
    # Python's own functools.lru_cache, which calls the wrapped object as
    # a plain Python callable - breaking EL's (interp, args) convention.
    env = _run_ffi_backed("""
import functools

@functools.lru_cache
def fib(n):
    return n if n < 2 else fib(n-1) + fib(n-2)

result = fib(15)
info = fib.cache_info()
fib.cache_clear()
after_clear = fib.cache_info()
""", monkeypatch)
    assert env["result"] == 610
    assert env["info"]["hits"] > 0
    assert env["after_clear"]["currsize"] == 0


def test_lru_cache_with_maxsize(monkeypatch):
    env = _run_ffi_backed("""
import functools

@functools.lru_cache(maxsize=2)
def square(n):
    return n * n

a = square(1)
b = square(2)
c = square(3)
info = square.cache_info()
""", monkeypatch)
    assert env["a"] == 1
    assert env["b"] == 4
    assert env["c"] == 9
    assert env["info"]["maxsize"] == 2
    assert env["info"]["currsize"] == 2


def test_cache_decorator(monkeypatch):
    env = _run_ffi_backed("""
import functools

@functools.cache
def cube(n):
    return n * n * n

r = cube(3)
""", monkeypatch)
    assert env["r"] == 27


def test_cmp_to_key_sorts_descending(monkeypatch):
    env = _run_ffi_backed("""
import functools

def cmp(a, b):
    return b - a

result = sorted([3, 1, 2], key=functools.cmp_to_key(cmp))
""", monkeypatch)
    assert env["result"] == [3, 2, 1]


def test_reduce_explicit_null_initializer_is_not_omission(monkeypatch):
    """Regression: the FFI reduce() used initializer=None as its own
    "no initializer given" sentinel, so an explicitly-passed null was
    treated as omitted - reduce(f, [1, 2], null) returned 1 instead of
    null, and reduce(f, [], null) raised TypeError instead of returning
    null (the pure_stdlib side and CPython both treat None as a real
    initial value).
    """
    env = _run_ffi_backed("""
import functools

r1 = functools.reduce(lambda acc, x: acc, [1, 2], null)
r2 = functools.reduce(lambda acc, x: acc, [], null)
r3 = functools.reduce(lambda acc, x: x if acc is null else acc + x, [1, 2], null)
try:
    r4 = functools.reduce(lambda acc, x: acc, [])
    r5 = "no error"
except TypeError:
    r5 = "TypeError"
""", monkeypatch)
    assert env["r1"] is None
    assert env["r2"] is None
    assert env["r3"] == 3
    assert env["r5"] == "TypeError"


def test_reduce_preserves_elinstance_identity(monkeypatch):
    """Regression test: functools.reduce()'s generic FFI argument
    conversion flattened every ELInstance in `iterable` into a plain
    dict of its fields before reduce() ever ran, so an accumulator
    relying on a custom __add__ (or any other method) crashed instead
    of actually combining the real objects.
    """
    env = _run_ffi_backed("""
import functools

class Vec:
    def __init__(x):
        self.x = x
    def __add__(other):
        return Vec(self.x + other.x)

vecs = [Vec(1), Vec(2), Vec(3)]
total = functools.reduce(lambda a, b: a + b, vecs)
r = total.x
""", monkeypatch)
    assert env["r"] == 6
