"""Regression test: a PEP 604 union type hint (`def f(x: int | str):`)
crashed with "unsupported operand type(s) for |: 'BuiltinFunction' and
'BuiltinFunction'" - annotations are evaluated eagerly (though never
enforced) to populate __annotations__, and `|` between two builtin-type
globals wasn't handled.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_union_annotation_does_not_crash():
    interp = run_code("""
def f(x: int | str) -> bool:
    return true
r = f(5)
""")
    assert interp.env.get("r") is True


def test_union_annotation_usable_with_isinstance():
    interp = run_code("""
def f(x: int | str):
    return isinstance(x, f.__annotations__["x"])
r1 = f(5)
r2 = f("hi")
r3 = f(5.5)
""")
    assert interp.env.get("r1") is True
    assert interp.env.get("r2") is True
    assert interp.env.get("r3") is False
