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
