"""`with cm() as <attr/subscript target>:` parsing and binding.

CPython's with-statement accepts any assignment target after `as`
(e.g. `with C() as b.x:` / `with C() as d["k"]:`). EL's parser only
accepted a bare identifier (or a parenthesized tuple/list pattern),
so an attribute/subscript target failed with "Expected ':'".
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


CM = """
class C:
    def __enter__(): return 5
    def __exit__(t, v, tb): return false
"""


def test_with_as_attribute_target():
    env = run(CM + """
class B: pass
b = B()
with C() as b.x:
    r = b.x
""")
    assert env["r"] == 5
    assert env["b"].x == 5


def test_with_as_subscript_target():
    env = run(CM + """
d = {}
with C() as d["k"]:
    r = d["k"]
""")
    assert env["r"] == 5
    assert env["d"] == {"k": 5}


def test_with_as_nested_attribute_target():
    env = run(CM + """
class Inner: pass
class Outer: pass
o = Outer()
o.inner = Inner()
with C() as o.inner.val:
    r = o.inner.val
""")
    assert env["r"] == 5


def test_with_as_plain_name_still_works():
    env = run(CM + """
with C() as x:
    r = x
""")
    assert env["r"] == 5


def test_async_with_as_attribute_target():
    env = run("""
import asyncio
class AC:
    async def __aenter__(): return 6
    async def __aexit__(t, v, tb): return false
class B: pass
b = B()
async def main():
    async with AC() as b.x:
        return b.x
r = asyncio.run(main())
""")
    assert env["r"] == 6
