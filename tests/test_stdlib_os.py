"""Tests for os stdlib module."""
from __future__ import annotations
import os as _os
import tempfile
import pytest
from el.interpreter import Interpreter, RuntimeErrorEL
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_getcwd():
    env = run("""
import os
cwd = os.getcwd()
""")
    assert env["cwd"] == _os.getcwd()


def test_getenv_existing():
    env = run("""
import os
home = os.getenv('HOME')
""")
    assert env["home"] == _os.environ.get("HOME")


def test_getenv_missing_default():
    env = run("""
import os
v = os.getenv('__EL_NO_SUCH_VAR__', 'default_val')
""")
    assert env["v"] == "default_val"


def test_join():
    env = run("""
import os
j = os.join('/tmp', 'subdir', 'file.txt')
""")
    assert env["j"] == "/tmp/subdir/file.txt"


def test_basename():
    env = run("""
import os
b = os.basename('/tmp/subdir/file.txt')
""")
    assert env["b"] == "file.txt"


def test_dirname():
    env = run("""
import os
d = os.dirname('/tmp/subdir/file.txt')
""")
    assert env["d"] == "/tmp/subdir"


def test_exists_true():
    env = run("""
import os
ex = os.exists('/tmp')
""")
    assert env["ex"] is True


def test_exists_false():
    env = run("""
import os
ex = os.exists('/no_such_dir_el_xyz_9876')
""")
    assert env["ex"] is False


def test_isdir():
    env = run("""
import os
d = os.isdir('/tmp')
f = os.isfile('/tmp')
""")
    assert env["d"] is True
    assert env["f"] is False


def test_abspath():
    env = run("""
import os
a = os.abspath('.')
""")
    assert env["a"] == _os.path.abspath(".")


def test_listdir():
    env = run("""
import os
files = os.listdir('/tmp')
count = len(files)
""")
    assert env["count"] > 0


def test_makedirs_rmdir(tmp_path):
    newdir = str(tmp_path / "a" / "b")
    env = run(f"""
import os
os.makedirs('{newdir}', exist_ok=true)
ex = os.exists('{newdir}')
""")
    assert env["ex"] is True


def test_splitext():
    env = run("""
import os
result = os.splitext('/tmp/file.tar.gz')
base = result[0]
ext = result[1]
""")
    assert env["base"] == "/tmp/file.tar"
    assert env["ext"] == ".gz"


def test_unlink_and_replace(tmp_path):
    """os.unlink (Python's POSIX-style alias for os.remove) and
    os.replace (rename-with-overwrite) were missing from the EL os module."""
    p1 = str(tmp_path / "a.txt")
    p2 = str(tmp_path / "b.txt")
    env = run(f"""
import os
with open('{p1}', 'w') as f:
    f.write('one')
with open('{p2}', 'w') as f:
    f.write('two')
os.unlink('{p1}')
after_unlink_1 = os.exists('{p1}')
after_unlink_2 = os.exists('{p2}')
os.replace('{p2}', '{p1}')
after_replace_1 = os.exists('{p1}')
after_replace_2 = os.exists('{p2}')
""")
    assert env["after_unlink_1"] is False
    assert env["after_unlink_2"] is True
    assert env["after_replace_1"] is True
    assert env["after_replace_2"] is False
    assert open(p1).read() == "two"
