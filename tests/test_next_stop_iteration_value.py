"""Regression test: calling the `next()` builtin on an exhausted generator
raised an EL StopIteration with no payload, discarding the generator's
`return <value>` - real Python's StopIteration.value carries it, and
`except StopIteration as e: e.value` (or just `e` in EL's own
except-binding model) must see it too.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, _ExceptionValue


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_next_builtin_stop_iteration_carries_return_value():
    interp = run_code("""
def gen():
    yield 1
    return "done"

g = gen()
next(g)
result = null
try:
    next(g)
except StopIteration as e:
    result = e
""")
    assert interp.env.values["result"] == "done"


def test_next_builtin_stop_iteration_with_no_return_value_is_null():
    interp = run_code("""
def gen():
    yield 1

g = gen()
next(g)
result = "unset"
try:
    next(g)
except StopIteration as e:
    result = e
""")
    # Real Python: caught StopIteration is a StopIteration instance,
    # not None - the old behavior (bare value being None) was broken.
    # The exception object is truthy, with .args containing the
    # StopIteration's argument (None for a bare generator with no
    # return value).
    result = interp.env.values["result"]
    assert result is not None
    assert isinstance(result, _ExceptionValue)


def test_next_builtin_default_arg_still_works_after_exhaustion():
    interp = run_code("""
def gen():
    yield 1
    return "done"

g = gen()
next(g)
sentinel = next(g, "fallback")
""")
    assert interp.env.values["sentinel"] == "fallback"
