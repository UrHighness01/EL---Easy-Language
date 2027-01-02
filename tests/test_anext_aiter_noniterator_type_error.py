"""
Regression tests: anext()/aiter() on objects lacking __anext__/__aiter__
must raise a catchable TypeError, not an internal uncatchable RuntimeErrorEL.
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


def test_anext_noniterator_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    async def main():
        global result
        try:
            x = await anext(5)
            result = "no error"
        except TypeError as e:
            result = str(e)
    await main()
    assert "int" in result
    assert "iterator" in result
    """)
    run_async(code)


def test_aiter_noniterable_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        aiter(5)
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "int" in result
    assert "iterable" in result
    """)
    run_async(code)
