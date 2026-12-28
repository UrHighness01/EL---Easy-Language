"""Regression tests: comprehension loop variables live in one shared
comprehension scope, so functions/lambdas created in the body late-bind to
the final value of the loop variable, matching Python (and matching EL's
own for-loop late-binding semantics after the for-loop scope fix).

Previously each iteration created a fresh block-scope Env for the loop
variable, so `[lambda: x for x in range(3)]` captured 0, 1, 2 per
iteration instead of every closure seeing the final value 2.
"""
import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(textwrap.dedent(code)).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_list_comprehension_closures_late_bind():
    interp = run_code("""
fs = [lambda: x for x in range(3)]
r = [f() for f in fs]
""")
    assert interp.env.get("r") == [2, 2, 2]


def test_dict_comprehension_closures_late_bind():
    interp = run_code("""
fs = [v for k, v in {k: (lambda: k) for k in range(3)}.items()]
r = [f() for f in fs]
""")
    assert interp.env.get("r") == [2, 2, 2]


def test_set_comprehension_closures_late_bind():
    interp = run_code("""
out = []
vals = {out.append(lambda: x) or x for x in range(3)}
r = [f() for f in out]
""")
    assert interp.env.get("vals") == {0, 1, 2}
    assert interp.env.get("r") == [2, 2, 2]


def test_generator_expression_closures_late_bind():
    interp = run_code("""
fs = list(lambda: x for x in range(3))
r = [f() for f in fs]
""")
    assert interp.env.get("r") == [2, 2, 2]


def test_extra_clause_closure_late_binds_both_variables():
    interp = run_code("""
fs = [lambda: (x, y) for x in range(2) for y in range(3)]
r = [f() for f in fs]
""")
    assert interp.env.get("r") == [(1, 2)] * 6


def test_async_list_comprehension_closures_late_bind():
    interp = run_code("""
import asyncio

async def agen():
    for i in range(3):
        yield i

async def main():
    fs = [lambda: x async for x in agen()]
    return [f() for f in fs]

r = asyncio.run(main())
""")
    assert interp.env.get("r") == [2, 2, 2]


def test_nested_comprehension_shadowing_uses_innermost_scope():
    interp = run_code("""
fs = [[lambda: x for x in range(2)] for x in range(3)]
r = [[f() for f in row] for row in fs]
""")
    assert interp.env.get("r") == [[1, 1], [1, 1], [1, 1]]


def test_comprehension_loop_var_still_does_not_leak_or_clobber():
    interp = run_code("""
def f():
    x = 5
    r = [x for x in range(3)]
    return [r, x]
r = f()
""")
    assert interp.env.get("r") == [[0, 1, 2], 5]
