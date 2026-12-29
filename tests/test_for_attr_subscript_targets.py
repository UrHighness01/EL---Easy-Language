"""`for <attr/subscript target> in ...:` parsing and binding.

CPython allows any assignment target as a for-loop target
(e.g. `for d["k"] in ...:`, `for b.x in ...:`). EL's target-pattern
parser only handled names/star/parenthesized patterns, so attribute
and subscript targets failed with "Expected 'in'". The interpreter's
_bind_pattern already supports attr/Index targets.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_for_attribute_target():
    env = run("""
class B: pass
b = B()
for b.x in [1, 2]:
    pass
r = b.x
""")
    assert env["r"] == 2


def test_for_subscript_target():
    env = run("""
d = {}
for d["k"] in [5]:
    pass
r = d["k"]
""")
    assert env["r"] == 5


def test_for_tuple_of_attr_and_subscript_targets():
    env = run("""
class B: pass
b = B()
d = {}
for b.x, d["k"] in [(1, 2), (3, 4)]:
    pass
r = [b.x, d["k"]]
""")
    assert env["r"] == [3, 4]


def test_async_for_attribute_target():
    env = run("""
import asyncio
class A:
    def __init__(): self.n = 0
    def __aiter__(): return self
    async def __anext__():
        self.n += 1
        if self.n > 2: raise StopAsyncIteration()
        return self.n
class B: pass
b = B()
async def main():
    out = []
    async for b.x in A():
        out.append(b.x)
    return out
r = asyncio.run(main())
""")
    assert env["r"] == [1, 2]
