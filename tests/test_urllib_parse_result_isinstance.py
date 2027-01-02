"""
Regression test: urllib.parse.ParseResult/SplitResult were not exported
from the FFI urllib.parse module, so `isinstance(urlparse(...), urllib.parse.ParseResult)`
raised "Attribute 'ParseResult' not found" instead of returning True as in
CPython.
"""
import os
import textwrap
import pytest

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


@pytest.fixture(autouse=True)
def _force_ffi_stdlib():
    old = os.environ.get("EL_PURE_STDLIB")
    os.environ["EL_PURE_STDLIB"] = "0"
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("EL_PURE_STDLIB", None)
        else:
            os.environ["EL_PURE_STDLIB"] = old


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_urlparse_result_isinstance():
    interp = run(textwrap.dedent("""
    import urllib.parse
    r = urllib.parse.urlparse("http://example.com/path")
    ok = isinstance(r, urllib.parse.ParseResult)
    """))
    assert interp.env.get('ok') is True


def test_urlsplit_result_isinstance():
    interp = run(textwrap.dedent("""
    import urllib.parse
    s = urllib.parse.urlsplit("http://example.com/path")
    ok = isinstance(s, urllib.parse.SplitResult)
    """))
    assert interp.env.get('ok') is True
