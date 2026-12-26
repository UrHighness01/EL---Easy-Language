"""Regression test: asyncio.timeout() (Python 3.11+) wasn't exported at
all ("Attribute 'timeout' not found"), despite real Python's asyncio
module exposing it as an async-context-manager alternative to wait_for().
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


@pytest.mark.skipif(sys.version_info < (3, 11), reason="asyncio.timeout needs Python 3.11+")
def test_timeout_context_manager_raises_on_expiry(capsys):
    code = """
import asyncio

async def main():
    try:
        async with asyncio.timeout(0.01):
            await asyncio.sleep(10)
    except TimeoutError:
        print("timed out")

asyncio.run(main())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["timed out"]


def test_timeout_attribute_exists_on_every_supported_python():
    # On Python < 3.11 this is None rather than raising - the import
    # itself must never fail regardless of version.
    code = """
import asyncio
r = asyncio.timeout
"""
    interp = run_code(code)
    assert 'r' in interp.env.values
