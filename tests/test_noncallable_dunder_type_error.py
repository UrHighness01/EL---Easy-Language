"""
Regression test: a non-callable __enter__/__exit__/__aenter__/__aexit__ must
raise a catchable TypeError (matching CPython), not an internal uncatchable
RuntimeErrorEL. EL methods use implicit self, so params are declared without it.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)


def test_with_noncallable_exit_raises_catchable_type_error():
    code = textwrap.dedent("""
    class A:
        def __enter__():
            return 5
        __exit__ = 10

    result = null
    try:
        with A() as x:
            pass
        result = "no error"
    except TypeError as e:
        result = str(e)

    assert "callable" in result
    """)
    run(code)


def test_with_noncallable_enter_raises_catchable_type_error():
    code = textwrap.dedent("""
    class A:
        __enter__ = 10
        def __exit__(exc):
            return false

    result = null
    try:
        with A() as x:
            pass
        result = "no error"
    except TypeError as e:
        result = str(e)

    assert "callable" in result
    """)
    run(code)


def test_async_with_noncallable_aexit_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    async def main():
        global result
        class A:
            async def __aenter__():
                return 5
            __aexit__ = 10

        try:
            async with A() as x:
                pass
            result = "no error"
        except TypeError as e:
            result = str(e)

    await main()
    assert "callable" in result
    """)
    run(code)
