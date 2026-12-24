"""Regression test: `type(x).__name__` previously raised "Left side of
'.' must be a module, class, or instance" whenever x was a non-
ELInstance value - type() deliberately returns a bare Python type-name
string for those (e.g. type([1, 2]) == "list"), but attribute access
didn't know that string already *is* the name, so accessing .__name__
on it (the common idiom for getting an exception class's name inside
an `except ... as e:` handler) failed.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_type_dunder_name_on_builtin_exception(capsys):
    run("""
try:
    raise KeyError("k")
except (ValueError, KeyError) as e:
    print(type(e).__name__)
""")
    assert capsys.readouterr().out.strip() == "KeyError"


def test_type_dunder_name_on_list():
    interp = run("""
result = type([1, 2]).__name__
""")
    assert interp.env.get("result") == "list"


def test_type_dunder_name_on_int():
    interp = run("""
result = type(5).__name__
""")
    assert interp.env.get("result") == "int"
