"""Regression test: asyncio.to_thread() wasn't exported at all ("Attribute
'to_thread' not found"), despite real Python's asyncio module exposing it
since Python 3.9 to run a blocking function off the event loop.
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


def test_to_thread_runs_function_and_returns_result(capsys):
    code = """
import asyncio

def add(a, b):
    return a + b

async def main():
    r = await asyncio.to_thread(add, 1, 2)
    print(r)

asyncio.run(main())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["3"]


def test_to_thread_forwards_kwargs_to_el_callables(capsys):
    """Regression: to_thread called EL callables with the old 3-positional
    (interp, args, kwargs) convention, which raised TypeError for EL
    Function/BuiltinFunction/ELClass callables whenever kwargs were passed.
    """
    code = """
import asyncio

def add(a, b=0, c=0):
    return a + b + c

def collect(a, **kw):
    return f"{a}:{kw.get('x')}:{kw.get('y')}"

class Point:
    def __init__(x, y=10):
        self.x = x
        self.y = y
    def total():
        return self.x + self.y

async def main():
    r1 = await asyncio.to_thread(add, 1, b=2)
    r2 = await asyncio.to_thread(add, 1, 2, c=3)
    r3 = await asyncio.to_thread(collect, 1, x=5, y=7)
    p = await asyncio.to_thread(Point, 3, y=4)
    print(r1, r2, r3, p.total())

asyncio.run(main())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["3 6 1:5:7 7"]
