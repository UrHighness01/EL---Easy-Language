"""Regression test: zipfile.ZipFile(buf, ...) didn't work when `buf` is
an EL-native file-like object (io.BytesIO() - what io.el's pure-EL
_BytesIO class returns, an ELInstance), only with a real Python file
object or filename.

Root cause: the generic "bare real Python callable bound directly as a
module attribute" call path in el/interpreter.py's eval_expr (used for
e.g. `ZipFile = _zipfile_module.ZipFile`, unlike PythonFunction-wrapped
calls) never ran any EL-to-Python argument conversion at all, so
zipfile's own internals (`self.fp.tell()`, `file.seekable`, ...) saw the
raw ELInstance directly and failed outright. Fixed by converting
arguments through el_to_python there too, which (after this same
session's fix) now wraps an EL-native file-like ELInstance in a generic
adapter exposing real Python .read()/.write()/.seek()/.seekable()/...
methods, instead of flattening it to a plain dict of fields. Also added
the EL io module's previously-missing seekable()/readable()/writable()
methods and a `whence` parameter to seek(), both of which zipfile's
internals call on the file object directly.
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


def test_zipfile_roundtrip_through_el_bytesio(capsys):
    code = """
import zipfile
import io

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as zf:
    zf.writestr("hello.txt", "hello world")
print(len(buf.getvalue()) > 0)

buf.seek(0)
with zipfile.ZipFile(buf, "r") as zf:
    print(zf.namelist())
    print(zf.read("hello.txt"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "['hello.txt']", "b'hello world'"]


def test_bytesio_seek_with_whence(capsys):
    code = """
import io
buf = io.BytesIO(b"hello world")
buf.seek(-5, 2)
print(buf.read())
buf.seek(0)
buf.seek(2, 1)
print(buf.read())
print(buf.seekable())
print(buf.readable())
print(buf.writable())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["b'world'", "b'llo world'", "True", "True", "True"]
