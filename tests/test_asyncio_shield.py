"""Regression test: asyncio.shield() wasn't exported at all ("Attribute
'shield' not found"), despite real Python's asyncio module exposing it
to protect an awaitable from cancellation.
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


def test_shield_returns_result(capsys):
    code = """
import asyncio

async def protected():
    await asyncio.sleep(0.001)
    return "shielded done"

async def main():
    result = await asyncio.shield(protected())
    print(result)

asyncio.run(main())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["shielded done"]
