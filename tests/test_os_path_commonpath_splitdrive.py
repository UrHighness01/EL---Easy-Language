"""Regression test: os.path.commonpath()/commonprefix()/splitdrive()
weren't exported at all, despite real Python's os.path module exposing
all three.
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


def test_commonpath_and_splitdrive(capsys):
    code = """
import os.path as op
print(op.commonpath(["/a/b/c", "/a/b/d"]))
print(op.commonprefix(["/a/b/c", "/a/b/d"]))
print(op.splitdrive("/a/b"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["/a/b", "/a/b/", "('', '/a/b')"]
