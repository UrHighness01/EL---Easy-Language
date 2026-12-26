"""Tests for sys stdlib module."""
from __future__ import annotations
import sys as _sys
from el.interpreter import Interpreter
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


def test_version_is_string():
    env = run("""
import sys
v = sys.version
""")
    assert isinstance(env["v"], str) and len(env["v"]) > 0


def test_platform():
    env = run("""
import sys
p = sys.platform
""")
    assert env["p"] == _sys.platform


def test_getrecursionlimit():
    env = run("""
import sys
rl = sys.getrecursionlimit()
""")
    assert env["rl"] == _sys.getrecursionlimit()


def test_setrecursionlimit():
    env = run("""
import sys
sys.setrecursionlimit(500)
rl = sys.getrecursionlimit()
sys.setrecursionlimit(1000)
""")
    assert env["rl"] == 500


def test_argv_is_list():
    env = run("""
import sys
argv = sys.argv
is_list = type(argv) == type([])
""")
    assert env["is_list"] is True


def test_version_info_supports_tuple_comparison_and_field_access():
    """sys.version_info previously came through as a plain EL list
    (python_to_el flattened it like any other tuple, since a structseq
    - a C-level tuple subclass - has no _fields attribute the way a
    collections.namedtuple does), losing both named-field attribute
    access (.major) and the ability to compare against a literal tuple
    with >=/<, which real Python's sys.version_info supports directly.
    """
    env = run("""
import sys
is_py3 = sys.version_info >= (3, 0)
major = sys.version_info.major
first_item = sys.version_info[0]
""")
    assert env["is_py3"] is True
    assert env["major"] == _sys.version_info.major
    assert env["first_item"] == _sys.version_info[0]


def test_getsizeof_intern_and_encoding_fns():
    """sys.getsizeof/intern/getdefaultencoding/getfilesystemencoding/
    getrefcount were missing from the EL sys module."""
    env = run("""
import sys
sz = sys.getsizeof([1, 2, 3])
s = sys.intern("hello")
enc = sys.getdefaultencoding()
fsenc = sys.getfilesystemencoding()
rc = sys.getrefcount([1, 2, 3])
got_default = sys.getsizeof([], 42)
""")
    assert isinstance(env["sz"], int) and env["sz"] > 0
    assert env["s"] == "hello"
    assert isinstance(env["enc"], str) and isinstance(env["fsenc"], str)
    assert env["rc"] >= 1
    assert env["got_default"] == _sys.getsizeof([])
