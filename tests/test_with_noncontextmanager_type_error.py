"""
Regression test: a sync `with` target missing __enter__/__exit__ must raise
a catchable TypeError, matching CPython, not an internal uncatchable
RuntimeErrorEL.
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


def test_with_noncontextmanager_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        with 5 as x:
            pass
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "int" in result
    """)
    run(code)


def test_with_noncontextmanager_inside_async_function():
    code = textwrap.dedent("""
    result = null
    async def main():
        global result
        try:
            with 5 as x:
                pass
            result = "no error"
        except TypeError as e:
            result = str(e)
    await main()
    assert "int" in result
    """)
    run(code)
