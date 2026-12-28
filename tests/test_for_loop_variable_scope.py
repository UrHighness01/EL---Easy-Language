"""Regression tests for for-loop target binding scope.

A `for x in ...` target is a normal assignment in Python: `x` lives in the
enclosing function/module scope (so it survives after the loop and overwrites
any existing variable), and closures created in the loop body late-bind to
that single variable. EL used to define the target only in a transient
per-iteration block scope, so it vanished after the loop and closures captured
each iteration's value instead.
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


def test_loop_variable_visible_after_loop():
    interp = run_code("""
for i in [1, 2, 3]:
    pass
after = i
""")
    assert interp.env.get("after") == 3


def test_loop_variable_overwrites_existing_binding():
    interp = run_code("""
i = "outer"
for i in [1, 2]:
    pass
after = i
""")
    assert interp.env.get("after") == 2


def test_closures_in_loop_late_bind_like_python():
    interp = run_code("""
fns = []
for i in range(3):
    def f():
        return i
    fns.append(f)
results = [f() for f in fns]
""")
    assert interp.env.get("results") == [2, 2, 2]


def test_unpacking_loop_target_survives_loop():
    interp = run_code("""
for a, b in [(1, 10), (2, 20)]:
    pass
after = [a, b]
""")
    assert interp.env.get("after") == [2, 20]


def test_loop_variable_is_function_local_after_loop():
    interp = run_code("""
def g():
    for i in [1, 2]:
        pass
    return i
r = g()
""")
    assert interp.env.get("r") == 2


def test_nested_loop_variables_both_survive():
    interp = run_code("""
def g():
    for i in [1, 2]:
        for j in [10, 20]:
            pass
    return [i, j]
r = g()
""")
    assert interp.env.get("r") == [2, 20]


def test_sync_for_in_async_function_survives_loop():
    interp = run_code("""
async def g():
    for i in [1, 2]:
        pass
    return i
r = await g()
""")
    assert interp.env.get("r") == 2


def test_async_for_variable_survives_loop():
    interp = run_code("""
async def agen():
    yield 1
    yield 2

async def g():
    async for i in agen():
        pass
    return i
r = await g()
""")
    assert interp.env.get("r") == 2
