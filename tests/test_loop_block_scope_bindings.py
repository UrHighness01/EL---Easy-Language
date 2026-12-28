"""Regression tests: statement bindings must go through scope-aware assign.

A `for` loop body runs in a transient block-scope Env. Function definitions
and `with ... as` targets used `Env.define` (writing directly into whatever
Env happened to be current) instead of `Env.assign` (the normal Python
assignment resolution that walks out of block scopes into the enclosing
real scope). As a result a `def` or `with ... as` inside a `for` loop
vanished after the loop, and a `def` did not overwrite an existing outer
binding of the same name.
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


def test_def_in_for_loop_survives_after_loop():
    interp = run_code("""
for i in [1]:
    def f():
        return 7
result = f()
""")
    assert interp.env.get("result") == 7


def test_def_in_for_loop_overwrites_outer_function():
    interp = run_code("""
def f():
    return 1
for i in [1]:
    def f():
        return 2
result = f()
""")
    assert interp.env.get("result") == 2


def test_def_in_for_loop_survives_within_function():
    interp = run_code("""
def outer():
    for i in [1]:
        def f():
            return i
    return f()

result = outer()
""")
    assert interp.env.get("result") == 1


def test_with_as_target_in_for_loop_survives_after_loop():
    interp = run_code("""
class Ctx:
    def __enter__():
        return 42
    def __exit__(exc):
        return false

for i in [1]:
    with Ctx() as x:
        pass
result = x
""")
    assert interp.env.get("result") == 42


def test_with_as_target_in_async_function_for_loop_survives():
    interp = run_code("""
class Ctx:
    def __enter__():
        return 99
    def __exit__(exc):
        return false

async def main():
    for i in [1]:
        with Ctx() as x:
            pass
    return x

result = await main()
""")
    assert interp.env.get("result") == 99


def test_nested_def_in_for_loop_after_loop():
    interp = run_code("""
for i in [1, 2]:
    def helper(v):
        return v * 10
result = helper(4)
""")
    assert interp.env.get("result") == 40
