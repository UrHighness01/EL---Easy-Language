"""
Regression: functools.lru_cache(typed=True) must cache arguments with
equal value but different type separately (e.g. 3 and 3.0), matching
CPython. Previously the `typed` flag was accepted but never used by
_make_cache_key, so typed=True behaved identically to typed=False.
"""
import os
import textwrap
import pytest

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


@pytest.fixture(autouse=True)
def _force_pure_stdlib():
    old = os.environ.get("EL_PURE_STDLIB")
    os.environ["EL_PURE_STDLIB"] = "1"
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("EL_PURE_STDLIB", None)
        else:
            os.environ["EL_PURE_STDLIB"] = old


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_typed_true_caches_int_and_float_separately():
    interp = run(textwrap.dedent("""
    import functools
    calls = []
    @functools.lru_cache(typed=true)
    def f(x):
        calls.append(x)
        return x
    f(3)
    f(3.0)
    num_calls = len(calls)
    info = f.cache_info()
    currsize = info.currsize
    """))
    assert interp.env.get('num_calls') == 2
    assert interp.env.get('currsize') == 2


def test_typed_false_default_treats_int_and_float_as_same_key():
    interp = run(textwrap.dedent("""
    import functools
    calls = []
    @functools.lru_cache()
    def f(x):
        calls.append(x)
        return x
    f(3)
    f(3.0)
    num_calls = len(calls)
    """))
    assert interp.env.get('num_calls') == 1


def test_typed_true_repeat_call_hits_cache():
    interp = run(textwrap.dedent("""
    import functools
    @functools.lru_cache(typed=true)
    def f(x):
        return x * 2
    f(3)
    f(3.0)
    f(3)
    f(3.0)
    info = f.cache_info()
    hits = info.hits
    misses = info.misses
    """))
    assert interp.env.get('hits') == 2
    assert interp.env.get('misses') == 2
