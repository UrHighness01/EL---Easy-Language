"""Tests for EL tempfile stdlib wrapper."""
from __future__ import annotations
import os
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_gettempdir():
    env = run("""
import tempfile
d = tempfile.gettempdir()
""")
    assert isinstance(env["d"], str)
    assert os.path.isdir(env["d"])


def test_mkstemp():
    env = run("""
import tempfile
path = tempfile.mkstemp(suffix=".txt")
""")
    path = env["path"]
    assert path.endswith(".txt")
    assert os.path.exists(path)
    os.unlink(path)


def test_mkdtemp():
    env = run("""
import tempfile
d = tempfile.mkdtemp(prefix="eltest_")
""")
    d = env["d"]
    assert os.path.isdir(d)
    assert "eltest_" in d
    os.rmdir(d)


def test_mkstemp_with_prefix():
    env = run("""
import tempfile
path = tempfile.mkstemp(prefix="myapp_", suffix=".log")
""")
    path = env["path"]
    assert "myapp_" in path
    assert path.endswith(".log")
    os.unlink(path)


def test_temporary_directory_context_manager():
    # Regression test: a raw (unwrapped) Python object's __exit__ - e.g.
    # tempfile.TemporaryDirectory() - expects Python's own 3-arg
    # (exc_type, exc_value, traceback) convention, but the 'with'
    # statement always called it with EL's single-exception-value
    # convention, raising "missing 2 required positional arguments"
    # on every use, even with no exception in the body.
    env = run("""
import tempfile
import os
path_inside = null
with tempfile.TemporaryDirectory() as d:
    path_inside = d
    ok_while_open = os.path.exists(d)
""")
    assert env["ok_while_open"] is True
    assert not os.path.exists(env["path_inside"])


def test_temporary_directory_cleans_up_on_exception():
    env = run("""
import tempfile
caught = false
path_inside = null
try:
    with tempfile.TemporaryDirectory() as d:
        path_inside = d
        raise ValueError("boom")
except ValueError:
    caught = true
""")
    assert env["caught"] is True
    assert not os.path.exists(env["path_inside"])


def test_temporary_file_and_spooled_temporary_file_exposed():
    """tempfile.TemporaryFile (and SpooledTemporaryFile) were missing
    from the EL tempfile wrapper ("Attribute 'TemporaryFile' not
    found")."""
    env = run("""
import tempfile
with tempfile.TemporaryFile() as f:
    f.write(b"hi")
    f.seek(0)
    data = f.read()
with tempfile.SpooledTemporaryFile() as sf:
    sf.write(b"abc")
    sf.seek(0)
    sdata = sf.read()
""")
    assert env["data"] == b"hi"
    assert env["sdata"] == b"abc"
