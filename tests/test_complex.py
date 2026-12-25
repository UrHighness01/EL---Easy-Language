import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    code = textwrap.dedent(src).lstrip('\n')
    prog = Parser(Lexer(code).lex()).parse()
    interp = Interpreter()
    interp.exec(prog)
    return interp


def test_complex_construction():
    interp = run("r = complex(1, 2)\n")
    assert interp.env.get('r') == complex(1, 2)


def test_complex_from_string():
    interp = run('r = complex("1+2j")\n')
    assert interp.env.get('r') == complex(1, 2)


def test_complex_arithmetic():
    interp = run("""
    a = complex(1, 2)
    b = complex(3, 4)
    r = a + b
    """)
    assert interp.env.get('r') == complex(4, 6)


def test_complex_real_imag_attrs():
    interp = run("""
    c = complex(3, 4)
    real = c.real
    imag = c.imag
    """)
    assert interp.env.get('real') == 3.0
    assert interp.env.get('imag') == 4.0


def test_complex_abs():
    interp = run("r = abs(complex(3, 4))\n")
    assert interp.env.get('r') == 5.0


def test_complex_dispatches_dunder_complex():
    # Regression test: complex(x) never dispatched __complex__ at all -
    # builtin_complex was registered as a plain Python function with no
    # interpreter reference, so it could never dispatch any EL dunder
    # and always fell straight to real Python's complex(), raising on
    # any ELInstance.
    interp = run("""
    class C:
        def __complex__():
            return complex(1, 2)
    r = complex(C())
    """)
    assert interp.env.get('r') == complex(1, 2)
