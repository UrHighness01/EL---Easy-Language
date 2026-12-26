"""Regression test: a top-level `async with` (executed via the sync
exec_stmt dispatcher's own async-with handling, a separate code path from
the one used inside an `async def`) never called __aexit__ at all when
the body raised a raw Python exception (e.g. an FFI error like
int("x")), rather than a UserExceptionEL. The in-function async-with path
already handled this; this duplicate top-level path did not.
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


def test_toplevel_async_with_calls_aexit_on_raw_python_exception(capsys):
    code = """
class ACM:
    async def __aenter__():
        print("aenter")
        return self
    async def __aexit__(exc_type, exc_val, exc_tb):
        print("aexit")
        return true

async with ACM() as a:
    x = int("not a number")
print("after")
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["aenter", "aexit", "after"]
