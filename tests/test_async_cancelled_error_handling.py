"""Regression tests: asyncio.CancelledError is a BaseException (not an
Exception) since Python 3.8, so several places in the interpreter's async
code paths that only caught `Exception` silently let a real task
cancellation bypass them entirely - a bare `except:` inside an async
function never caught it, and a plain (non-async) `with` block used
inside an async function never ran its __exit__ when the task was
cancelled mid-await inside the block.
"""
import asyncio

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_bare_except_catches_cancelled_error(capsys):
    code = """
import asyncio

async def main():
    task = asyncio.current_task()
    async def canceller():
        await asyncio.sleep(0.01)
        task.cancel()
    asyncio.create_task(canceller())
    try:
        await asyncio.sleep(10)
    except:
        print("bare except caught cancellation")
    print("after")

asyncio.run(main())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["bare except caught cancellation", "after"]


def test_typed_except_exception_does_not_catch_cancelled_error():
    code = """
import asyncio

async def main():
    task = asyncio.current_task()
    async def canceller():
        await asyncio.sleep(0.01)
        task.cancel()
    asyncio.create_task(canceller())
    try:
        await asyncio.sleep(10)
    except Exception:
        return "wrongly caught"
    return "unreached"

asyncio.run(main())
"""
    try:
        run_code(code)
        assert False, "expected CancelledError to propagate"
    except asyncio.CancelledError:
        pass


def test_sync_with_inside_async_function_runs_exit_on_cancellation(capsys):
    code = """
import asyncio

class CM:
    def __enter__():
        print("enter")
        return self
    def __exit__(exc_type, exc_val, exc_tb):
        print("exit", exc_type is asyncio.CancelledError)
        return true

async def main():
    task = asyncio.current_task()
    async def canceller():
        await asyncio.sleep(0.01)
        task.cancel()
    asyncio.create_task(canceller())
    with CM():
        await asyncio.sleep(10)
    print("after")

asyncio.run(main())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["enter", "exit True", "after"]
