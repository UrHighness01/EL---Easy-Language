"""Regression test: secrets, zlib, gzip, shutil, platform, inspect, and
traceback weren't implemented at all ("Module '...' not found").
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_secrets_token_hex(monkeypatch):
    env = run("""
import secrets
r = len(secrets.token_hex(8))
""", monkeypatch)
    assert env["r"] == 16


def test_zlib_roundtrip(monkeypatch):
    env = run("""
import zlib
data = zlib.compress(b"hello world hello world")
r = zlib.decompress(data)
""", monkeypatch)
    assert env["r"] == b"hello world hello world"


def test_gzip_roundtrip(monkeypatch):
    env = run("""
import gzip
data = gzip.compress(b"test")
r = gzip.decompress(data)
""", monkeypatch)
    assert env["r"] == b"test"


def test_shutil_which(monkeypatch):
    env = run("""
import shutil
r = shutil.which("ls") is not null
""", monkeypatch)
    assert env["r"] is True


def test_platform_system(monkeypatch):
    env = run("""
import platform
r = platform.system() is not null
""", monkeypatch)
    assert env["r"] is True


def test_inspect_signature_on_el_function(monkeypatch):
    env = run("""
import inspect
def foo(a, b, c=1):
    pass
r = str(inspect.signature(foo))
""", monkeypatch)
    # inspect.signature now shows default values too (matching real
    # Python), not just bare parameter names.
    assert env["r"] == "(a, b, c=1)"


def test_inspect_signature_with_varargs(monkeypatch):
    env = run("""
import inspect
def f(a, b, *args, **kwargs):
    pass
r = str(inspect.signature(f))
""", monkeypatch)
    assert env["r"] == "(a, b, *args, **kwargs)"


def test_traceback_format_exc_reports_real_exception(monkeypatch):
    env = run("""
import traceback
msg = null
try:
    1 / 0
except Exception as e:
    msg = traceback.format_exc()
""", monkeypatch)
    assert "ZeroDivisionError" in env["msg"]


def test_gzip_gzipfile_class_exposed(monkeypatch):
    """gzip.GzipFile (and BadGzipFile) weren't exposed by the wrapper -
    only compress/decompress/open - so gzip.GzipFile(fileobj=...)
    raised "Attribute 'GzipFile' not found"."""
    env = run("""
import gzip
import io
data = b"hello world " * 20
buf = io.BytesIO()
with gzip.GzipFile(fileobj=buf, mode="wb") as f:
    f.write(data)
compressed = buf.getvalue()
smaller = len(compressed) < len(data)
r = gzip.GzipFile(fileobj=io.BytesIO(compressed), mode="rb")
roundtrip = r.read() == data
""", monkeypatch)
    assert env["smaller"] is True
    assert env["roundtrip"] is True


def test_zlib_compressobj_decompressobj(monkeypatch):
    """zlib.compressobj()/decompressobj() (and zlib.error) were missing
    from the EL zlib wrapper ("Attribute 'compressobj' not found")."""
    env = run("""
import zlib
co = zlib.compressobj()
data = co.compress(b"hello ") + co.flush()
do = zlib.decompressobj()
out = do.decompress(data)
""", monkeypatch)
    assert env["out"] == b"hello "


def test_zlib_crc32_adler32(monkeypatch):
    env = run("""
import zlib
c = zlib.crc32(b"hello")
a = zlib.adler32(b"hello")
""", monkeypatch)
    assert env["c"] == 907060870
    assert env["a"] == 103547413


def test_platform_python_version_tuple_and_architecture(monkeypatch):
    """platform.python_version_tuple(), python_implementation(),
    architecture(), libc_ver() were missing from the EL platform
    wrapper ("Attribute ... not found")."""
    env = run("""
import platform
tup = platform.python_version_tuple()
impl = platform.python_implementation()
arch = platform.architecture()
libc = platform.libc_ver()
""", monkeypatch)
    assert len(env["tup"]) == 3 and env["tup"][0].isdigit()
    assert env["impl"] == "CPython"
    assert len(env["arch"]) == 2
    assert len(env["libc"]) == 2
