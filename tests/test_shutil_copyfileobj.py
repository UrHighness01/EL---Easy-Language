"""Regression test: shutil.copyfileobj() ("Attribute 'copyfileobj' not
found") wasn't exported at all, despite real Python's shutil module
exposing it to copy data between two file-like objects.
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


def test_copyfileobj_between_bytesio(capsys):
    code = """
import shutil
import io

src = io.BytesIO(b"copy this data")
dst = io.BytesIO()
shutil.copyfileobj(src, dst)
print(dst.getvalue())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["b'copy this data'"]
