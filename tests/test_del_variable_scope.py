"""Regression tests for `del name` scope resolution and error type.

EL executes for-loop bodies in a transient block-scope Env, while plain
assignments (including loop targets) land in the enclosing real scope.
`del name` only looked in `self.env.values`, so inside a for/async-for
body it failed to find a variable living in the enclosing module/function
scope and raised "name 'x' is not defined" even when x existed. It also
ignored `global`/`nonlocal` declarations, and raised an untagged
RuntimeErrorEL that an EL `except NameError:` could not catch.

Python's `del name` deletes the nearest binding in the current real
scope (honoring global/nonlocal), works the same inside loop bodies
(which aren't scopes in Python), and raises NameError when missing.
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


def test_del_in_for_body_deletes_enclosing_module_binding():
    interp = run_code("""
x = 1
for i in [1]:
    del x
gone = false
try:
    y = x
except NameError:
    gone = true
""")
    assert interp.env.get("gone") is True


def test_del_in_for_body_deletes_enclosing_function_local():
    interp = run_code("""
def f():
    x = 1
    for i in [1]:
        del x
    try:
        y = x
        return "still"
    except NameError:
        return "gone"
res = f()
""")
    assert interp.env.get("res") == "gone"


def test_del_loop_target_inside_loop():
    interp = run_code("""
for i in [1, 2]:
    if i == 2:
        del i
gone = false
try:
    y = i
except NameError:
    gone = true
""")
    assert interp.env.get("gone") is True


def test_del_missing_name_is_catchable_nameerror():
    interp = run_code("""
caught = null
try:
    del zzz
except NameError as e:
    caught = type(e).__name__
""")
    assert interp.env.get("caught") == "NameError"


def test_del_global_in_function_and_loop_body():
    interp = run_code("""
x = 1
def f():
    global x
    for i in [1]:
        del x
f()
gone = false
try:
    y = x
except NameError:
    gone = true
""")
    assert interp.env.get("gone") is True


def test_del_nonlocal_deletes_enclosing_function_binding():
    interp = run_code("""
def outer():
    v = 1
    def inner():
        nonlocal v
        del v
    inner()
    try:
        y = v
        return "still"
    except NameError:
        return "gone"
res = outer()
""")
    assert interp.env.get("res") == "gone"


def test_del_in_inner_function_does_not_touch_module_binding():
    interp = run_code("""
x = 1
def f():
    del x
caught = false
try:
    f()
except NameError:
    caught = true
res = x
""")
    assert interp.env.get("caught") is True
    assert interp.env.get("res") == 1


def test_del_in_async_for_body_deletes_enclosing_binding():
    interp = run_code("""
import asyncio

class AIter:
    def __init__():
        self.n = 0
    def __aiter__():
        return self
    async def __anext__():
        if self.n < 1:
            self.n += 1
            return 1
        raise StopAsyncIteration()

async def g():
    x = 1
    async for i in AIter():
        del x
    try:
        y = x
        return "still"
    except NameError:
        return "gone"
res = asyncio.run(g())
""")
    assert interp.env.get("res") == "gone"
