"""Regression test: `result = yield from some_generator()` always bound
`result` to null, discarding the delegate generator's `return <value>`
- both generator-suspension code paths iterated the delegate with a
plain `for` loop, which silently discards StopIteration.value (the
real suspension path) or never captured it at all (the
_generator_yields fallback path), instead of using iter()/next() to
observe it the way Python's own `yield from` expression does.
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


def test_yield_from_propagates_return_value():
    interp = run_code("""
def inner_gen():
    yield 1
    yield 2
    return "inner_done"

def outer_gen():
    result = yield from inner_gen()
    yield result

g = outer_gen()
r = list(g)
""")
    assert interp.env.get("r") == [1, 2, "inner_done"]


def test_yield_from_with_no_return_value_is_null():
    interp = run_code("""
def inner_gen():
    yield 1

def outer_gen():
    result = yield from inner_gen()
    yield result

g = outer_gen()
r = list(g)
""")
    assert interp.env.get("r") == [1, None]
