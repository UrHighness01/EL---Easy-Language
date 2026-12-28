"""Regression tests for async-generator method binding and argument
handling, plus classmethod/super generator binding.

Previously:
- AsyncGeneratorFunction.__call__ only copied _default_exprs/vararg/
  kwvar onto the resulting AsyncGenerator, dropping _bound_self (and
  _bound_class/_bound_class_only), and AsyncGenerator._create_python_
  generator never injected 'self'/'cls' - so an async generator method
  reading self failed with "Undefined variable 'self'". **kwargs was
  likewise never copied/injected, failing with Undefined variable.
- The direct call path for AsyncGeneratorFunction mapped keywords into
  positional slots, accepting keyword-only params positionally and
  accepting positional-only params by keyword.
- ClassMethodDescriptor binding in ELClass/ELInstance/ELSuper wrapped
  any non-AsyncFunction callable in a plain Function copy, corrupting
  classmethod generator functions; Generator._ensure_started didn't
  inject 'cls' for classmethod-bound generators either.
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


def test_async_generator_instance_method_has_self():
    interp = run_code("""
import asyncio

class Counter:
    def __init__():
        self.values = [1, 2, 3]

    async def stream():
        for v in self.values:
            yield v

async def consume():
    out = []
    async for x in Counter().stream():
        out.append(x)
    return out

result = asyncio.run(consume())
""")
    assert interp.env.values["result"] == [1, 2, 3]


def test_async_generator_classmethod_and_staticmethod():
    interp = run_code("""
import asyncio

class Factory:
    tag = "ok"

    @classmethod
    async def gen():
        yield cls.tag

    @staticmethod
    async def sgen():
        yield 7

async def consume():
    a = await Factory.gen().__anext__()
    b = await Factory().gen().__anext__()
    c = await Factory.sgen().__anext__()
    return [a, b, c]

result = asyncio.run(consume())
""")
    assert interp.env.values["result"] == ["ok", "ok", 7]


def test_async_generator_kwargs_and_var_kwargs():
    interp = run_code("""
import asyncio

async def agen(a, b=2, **kw):
    yield (a, b, kw)

async def consume():
    first = await agen(b=9, a=1).__anext__()
    second = await agen(1, x=2, y=3).__anext__()
    return [first, second]

result = asyncio.run(consume())
""")
    assert interp.env.values["result"] == [[1, 9, {}], [1, 2, {"x": 2, "y": 3}]]


def test_async_generator_argument_validation():
    interp = run_code("""
import asyncio

async def kwonly(a, *, b=2):
    yield (a, b)

async def posonly(a, /):
    yield a

async def consume():
    out = []
    out.append(await kwonly(1, b=5).__anext__())

    try:
        await kwonly(1, 5).__anext__()
        out.append("kwonly-positional-accepted")
    except TypeError:
        out.append("kwonly-positional-rejected")

    try:
        await posonly(a=3).__anext__()
        out.append("posonly-keyword-accepted")
    except TypeError:
        out.append("posonly-keyword-rejected")

    try:
        await kwonly(1, a=2).__anext__()
        out.append("duplicate-accepted")
    except TypeError:
        out.append("duplicate-rejected")

    try:
        await posonly(1, 2).__anext__()
        out.append("too-many-accepted")
    except TypeError:
        out.append("too-many-rejected")

    return out

result = asyncio.run(consume())
""")
    assert interp.env.values["result"] == [
        [1, 5],
        "kwonly-positional-rejected",
        "posonly-keyword-rejected",
        "duplicate-rejected",
        "too-many-rejected",
    ]


def test_sync_generator_classmethod_and_validation():
    interp = run_code("""
class Base:
    label = "base"

    @classmethod
    def gen():
        yield cls.label

class Sub(Base):
    label = "sub"

    @classmethod
    def gen():
        yield from super().gen()
        yield cls.label

posonly_error = false
duplicate_error = false

def gpo(a, /):
    yield a

def gdup(a):
    yield a

try:
    list(gpo(a=1))
except TypeError:
    posonly_error = true

try:
    list(gdup(1, a=2))
except TypeError:
    duplicate_error = true

result = [list(Sub.gen()), posonly_error, duplicate_error]
""")
    assert interp.env.values["result"] == [["sub", "sub"], True, True]


def test_super_generator_method_binding():
    interp = run_code("""
class Base:
    def gen():
        yield "base"

    async def agen():
        yield "abase"

class Sub(Base):
    def gen():
        yield from super().gen()
        yield "sub"

    async def agen():
        async for x in super().agen():
            yield x + "!"
        yield "sub"

import asyncio

async def consume():
    out = []
    async for x in Sub().agen():
        out.append(x)
    return out

result = [list(Sub().gen()), asyncio.run(consume())]
""")
    assert interp.env.values["result"] == [["base", "sub"], ["abase!", "sub"]]
