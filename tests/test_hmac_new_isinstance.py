"""
Regression test: hmac.new(...) factory function must be tagged with
_python_type so isinstance(result, hmac.new) works, matching the pattern
used for other FFI stdlib factories this session (array.array,
itertools.islice, functools.partial, etc).

Before the fix, isinstance(h, hmac.new) raised an uncatchable internal
RuntimeErrorEL("isinstance() arg 2 must be a class or tuple of classes")
for any h, since the bare `new` function lacked a _python_type tag.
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


def test_hmac_new_isinstance_true_for_hmac_object():
    interp = run(textwrap.dedent("""
    import hmac
    h = hmac.new(b"key", b"msg", "sha256")
    r = isinstance(h, hmac.new)
    """))
    assert interp.env.get('r') is True


def test_hmac_new_isinstance_false_for_other_objects():
    interp = run(textwrap.dedent("""
    import hmac
    r = isinstance(5, hmac.new)
    """))
    assert interp.env.get('r') is False
