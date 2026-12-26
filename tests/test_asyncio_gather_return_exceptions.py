"""Regression test: asyncio.gather() didn't accept the return_exceptions
keyword argument, despite real Python's asyncio.gather() supporting it to
collect failures alongside successful results instead of propagating the
first exception.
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


def test_gather_return_exceptions_collects_errors(capsys):
    code = """
import asyncio

async def ok():
    return 42

async def fails():
    raise ValueError("boom")

async def main():
    results = await asyncio.gather(ok(), fails(), return_exceptions=true)
    print(len(results))
    print(results[0])
    print(isinstance(results[1], ValueError))

asyncio.run(main())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["2", "42", "True"]


def test_gather_without_return_exceptions_still_raises(capsys):
    code = """
import asyncio

async def fails():
    raise ValueError("boom")

async def main():
    try:
        await asyncio.gather(fails())
    except ValueError as e:
        print("caught", e)

asyncio.run(main())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["caught boom"]
