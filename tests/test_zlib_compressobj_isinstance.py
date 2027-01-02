"""
Regression test: zlib.compressobj()/decompressobj() factory functions
must be tagged with _python_type so isinstance() against the real zlib
Compress/Decompress type works, matching CPython, instead of crashing
with an uncatchable internal error (same bug class as functools.partial/
hmac.new fixed earlier this session).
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


def test_compressobj_isinstance():
    interp = run(textwrap.dedent("""
    import zlib
    co = zlib.compressobj()
    r = isinstance(co, zlib.compressobj)
    """))
    assert interp.env.get('r') is True


def test_decompressobj_isinstance():
    interp = run(textwrap.dedent("""
    import zlib
    do = zlib.decompressobj()
    r = isinstance(do, zlib.decompressobj)
    """))
    assert interp.env.get('r') is True
