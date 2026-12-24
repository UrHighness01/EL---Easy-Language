"""Regression tests for the id() and ascii() builtins.

Both were entirely missing ('Undefined variable id/ascii').
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_id_returns_stable_identity():
    interp = run("""
a = [1, 2]
b = a
same = id(a) == id(b)
diff = id(a) != id([1, 2])
""")
    assert interp.env.get('same') is True
    assert interp.env.get('diff') is True


def test_ascii_escapes_non_ascii_string():
    interp = run("""
r = ascii("h\\u00e9llo")
""")
    assert interp.env.get('r') == "'h\\xe9llo'"


def test_ascii_uses_repr_of_el_instance():
    interp = run("""
class C:
    def __repr__():
        return "C(\\u00e9)"
r = ascii(C())
""")
    assert interp.env.get('r') == "C(\\xe9)"
