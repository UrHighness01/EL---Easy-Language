"""Regression test: a @dataclass-generated class had no __match_args__
("Attribute '__match_args__' not found"), so it couldn't be used with
positional pattern matching (case Vec(x, y):), despite real Python
auto-generating __match_args__ from the dataclass's own field order.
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


def test_dataclass_has_match_args_and_supports_positional_patterns(capsys):
    code = """
from dataclasses import dataclass

@dataclass
class Vec:
    x: int
    y: int

print(Vec.__match_args__)

match Vec(1, 2):
    case Vec(0, 0):
        print("origin")
    case Vec(x, y):
        print("point", x, y)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["('x', 'y')", "point 1 2"]
