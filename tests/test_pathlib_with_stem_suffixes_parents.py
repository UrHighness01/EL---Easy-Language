"""Regression test: Path.with_stem()/.suffixes/.parents were entirely
missing from el/pure_stdlib/pathlib.el's Path class.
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


def test_with_stem():
    code = """
from pathlib import Path
p = Path("/a/b/c.tar.gz")
r = str(p.with_stem("newname"))
"""
    interp = run_code(code)
    assert interp.env.get('r') == "/a/b/newname.gz"


def test_suffixes():
    code = """
from pathlib import Path
p = Path("/a/b/c.tar.gz")
r = p.suffixes
"""
    interp = run_code(code)
    assert interp.env.get('r') == ['.tar', '.gz']


def test_suffixes_no_extension():
    code = """
from pathlib import Path
p = Path("/a/b/noext")
r = p.suffixes
"""
    interp = run_code(code)
    assert interp.env.get('r') == []


def test_parents():
    code = """
from pathlib import Path
p = Path("/a/b/c.tar.gz")
r = [str(x) for x in p.parents]
"""
    interp = run_code(code)
    assert interp.env.get('r') == ["/a/b", "/a", "/"]
