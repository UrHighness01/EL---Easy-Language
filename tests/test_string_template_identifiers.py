"""Regression test: string.Template.get_identifiers()/is_valid() (real
Python 3.11+ additions) weren't implemented at all. Since this is pure
EL logic over the template's own _scan() with no actual dependency on
the host Python version, both are added unconditionally here rather
than version-gated.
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


def test_get_identifiers_and_is_valid(capsys):
    code = """
from string import Template

t = Template("$name is ${age} years old, $name again")
print(t.get_identifiers())
print(t.is_valid())

bad = Template("$name is ${unterminated")
print(bad.is_valid())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["['name', 'age']", "True", "False"]
