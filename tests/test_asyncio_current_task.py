"""Regression test: asyncio.current_task() and asyncio.all_tasks()
weren't exported at all ("Attribute 'current_task' not found"), despite
real Python's asyncio module exposing both.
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


def test_current_task_returns_running_task(capsys):
    code = """
import asyncio

async def main():
    t = asyncio.current_task()
    print(t is not null)
    print(t in asyncio.all_tasks())

asyncio.run(main())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "True"]
