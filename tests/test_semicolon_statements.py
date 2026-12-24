"""Regression test: a semicolon as a statement separator (`a = 1; b = 2`)
raised "Unexpected character ';'" - the lexer never handled ';' at all,
even though it's a common idiom for putting multiple statements on one
line (e.g. `setup(); teardown()`).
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


def test_two_statements_on_one_line():
    interp = run_code("a = 1; b = 2")
    assert interp.env.get("a") == 1
    assert interp.env.get("b") == 2


def test_three_calls_on_one_line(capsys):
    run_code('print(1); print(2); print(3)')
    assert capsys.readouterr().out.strip().splitlines() == ["1", "2", "3"]


def test_semicolon_inside_function_body(capsys):
    run_code("""
def f():
    x = 1; y = 2
    print(x, y)
f()
""")
    assert capsys.readouterr().out.strip() == "1 2"


def test_trailing_semicolon_is_harmless():
    interp = run_code("a = 1;\nb = 2;\n")
    assert interp.env.get("a") == 1
    assert interp.env.get("b") == 2
