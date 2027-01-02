"""
Regression test: declaring a class with the same base class listed twice
(e.g. `class C(A, A): pass`) must raise a catchable TypeError with CPython's
"duplicate base class" message, not the unrelated MRO-conflict message.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str) -> Interpreter:
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_duplicate_base_class_raises_type_error():
    interp = run(textwrap.dedent("""
    class A:
        pass
    caught = false
    message = null
    try:
        class C(A, A):
            pass
    except TypeError as e:
        caught = true
        message = str(e)
    """))
    assert interp.env.get('caught') is True
    assert "duplicate base class" in interp.env.get('message')
    assert "A" in interp.env.get('message')


def test_non_duplicate_multiple_bases_still_work():
    interp = run(textwrap.dedent("""
    class A:
        pass
    class B:
        pass
    class C(A, B):
        pass
    names = [c.__name__ for c in C.__mro__]
    """))
    assert interp.env.get('names') == ['C', 'A', 'B', 'object']
