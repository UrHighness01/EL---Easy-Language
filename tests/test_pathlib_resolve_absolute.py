"""Regression test: Path.resolve()/Path.absolute() ("Attribute
'resolve' not found") weren't implemented at all, despite real Python's
pathlib exposing both.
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


def test_resolve_collapses_dots_and_absolute_joins_cwd(capsys):
    code = """
from pathlib import Path
import os

p = Path("a/./b/../c")
resolved = p.resolve()
print(resolved.is_absolute())
print(str(resolved).endswith("a" + os.sep + "c") or str(resolved).endswith("a/c"))

abs_p = Path("x").absolute()
print(abs_p.is_absolute())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "True", "True"]
