"""Regression tests for fn.__code__.co_argcount.

EL functions had no __code__ attribute at all (not even visible to
hasattr/getattr), so introspection idioms like
`fn.__code__.co_argcount` crashed instead of reporting the number of
positional parameters, as real Python does.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_code_argcount_basic():
    interp = run("""
def add3(a, b, c):
    return a + b + c
n = add3.__code__.co_argcount
""")
    assert interp.env.get("n") == 3


def test_code_argcount_excludes_keyword_only_params():
    interp = run("""
def f(a, b, *, c):
    return a + b + c
n = f.__code__.co_argcount
""")
    assert interp.env.get("n") == 2


def test_hasattr_and_getattr_see_code_attribute():
    interp = run("""
def f(a, b):
    return a + b
has = hasattr(f, "__code__")
n = getattr(f, "__code__").co_argcount
""")
    assert interp.env.get("has") is True
    assert interp.env.get("n") == 2


def test_curry_decorator_using_code_argcount():
    interp = run("""
def curry(fn):
    sig_params = fn.__code__.co_argcount if hasattr(fn, "__code__") else 2
    def curried(*args):
        if len(args) >= sig_params:
            return fn(*args)
        def more(*more_args):
            return curried(*(args + more_args))
        return more
    return curried

def add3(a, b, c):
    return a + b + c

curried_add = curry(add3)
result = curried_add(1)(2)(3)
""")
    assert interp.env.get("result") == 6
