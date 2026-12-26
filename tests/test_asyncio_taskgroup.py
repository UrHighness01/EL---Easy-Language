"""Regression test: asyncio.TaskGroup (Python 3.11+) wasn't exported at
all ("Attribute 'TaskGroup' not found"), despite real Python's asyncio
module exposing it.
"""
import sys
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


@pytest.mark.skipif(sys.version_info < (3, 11), reason="asyncio.TaskGroup needs Python 3.11+")
def test_taskgroup_runs_tasks():
    code = """
import asyncio

async def main():
    async with asyncio.TaskGroup() as tg:
        tg.create_task(asyncio.sleep(0.001))
        tg.create_task(asyncio.sleep(0.001))
    return "done"

r = asyncio.run(main())
"""
    interp = run_code(code)
    assert interp.env.get('r') == "done"


def test_taskgroup_attribute_exists_on_every_supported_python():
    # On Python < 3.11 this is None rather than raising - the import
    # itself must never fail regardless of version.
    code = """
import asyncio
r = asyncio.TaskGroup
"""
    interp = run_code(code)
    assert 'r' in interp.env.values
