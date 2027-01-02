"""
Regression test: array.array(...) instances must be recognized by
isinstance(x, array.array) - requires array.array to carry a _python_type
tag so the factory function unwraps to the real array.array type.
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


def test_array_isinstance_true():
    code = textwrap.dedent("""
    import array
    a = array.array("i", [1, 2, 3])
    assert isinstance(a, array.array) == true
    """)
    run(code)


def test_array_isinstance_false_for_other_type():
    code = textwrap.dedent("""
    import array
    assert isinstance([1, 2, 3], array.array) == false
    """)
    run(code)
