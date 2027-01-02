"""
Regression test: repr() of a classmethod accessed via the class (C.cm)
must show CPython's "<bound method C.cm of <class 'C'>>" format, not
a plain "<function cm at 0x...>" that drops the bound-method marker
and the class it is bound to.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_classmethod_repr_via_class():
    interp = run_code(textwrap.dedent("""
    class C:
        @classmethod
        def cm():
            return 1

    r = repr(C.cm)
    """))
    r = interp.env.get('r')
    assert r == "<bound method C.cm of <class 'C'>>"


def test_classmethod_repr_via_instance():
    interp = run_code(textwrap.dedent("""
    class C:
        @classmethod
        def cm():
            return 1

    c = C()
    r = repr(c.cm)
    """))
    r = interp.env.get('r')
    assert r == "<bound method C.cm of <class 'C'>>"
