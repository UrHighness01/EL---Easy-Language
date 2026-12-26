"""Regression test: difflib.Differ() ("Attribute 'Differ' not found")
wasn't exported at all, despite real Python's difflib module exposing
it for human-readable line-by-line diffs.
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


def test_differ_compare(capsys):
    code = """
import difflib
d = difflib.Differ()
r = list(d.compare(["a", "b", "c"], ["a", "x", "c"]))
print(r)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["['  a', '- b', '+ x', '  c']"]
