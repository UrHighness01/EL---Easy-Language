"""
Regression tests: await / async-for / async-with on non-awaitable/non-iterable/
non-context-manager objects must raise a catchable TypeError, not an internal
uncatchable RuntimeErrorEL.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_async(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)


def test_await_noncoroutine_raises_catchable_type_error():
    code = textwrap.dedent("""
    caught = null
    async def main():
        global caught
        try:
            x = await 5
        except TypeError as e:
            caught = str(e)
    await main()
    """)
    run_async(code)


def test_await_noncoroutine_message_mentions_int_and_awaited():
    code = textwrap.dedent("""
    result = null
    async def main():
        global result
        try:
            x = await 5
            result = "no error"
        except TypeError as e:
            result = str(e)
    await main()
    assert "int" in result
    assert "awaited" in result
    """)
    run_async(code)


def test_async_for_noniterable_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    async def main():
        global result
        try:
            async for x in 5:
                pass
            result = "no error"
        except TypeError as e:
            result = str(e)
    await main()
    assert "int" in result
    """)
    run_async(code)


def test_async_with_noncontextmanager_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    async def main():
        global result
        try:
            async with 5 as x:
                pass
            result = "no error"
        except TypeError as e:
            result = str(e)
    await main()
    assert "int" in result
    """)
    run_async(code)
