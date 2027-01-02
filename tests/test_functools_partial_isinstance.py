"""
Regression test: `functools.partial` (the bare factory function) must be
tagged with _python_type so isinstance(x, functools.partial) doesn't crash
with an uncatchable internal RuntimeErrorEL ("isinstance() arg 2 must be a
class or tuple of classes"), matching CPython's behavior of returning False
for any non-matching x instead of raising. Same bug class as the itertools/
collections/array isinstance fixes elsewhere this session.

Note: EL's functools.partial() always wraps EL-visible callables (including
FFI-exposed native ones, which come back as PythonFunction) in the internal
_ELPartial class rather than real functools.partial - an established design
choice, not part of this bug - so isinstance(p, functools.partial) is
expected to return False for any EL-constructed partial; what mattered is
that the check no longer raises.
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


def test_isinstance_against_functools_partial_does_not_crash():
    interp = run(textwrap.dedent("""
    import functools
    p = functools.partial(abs, -5)
    value = p()
    not_a_partial = isinstance(5, functools.partial)
    is_ours = isinstance(p, functools.partial)
    """))
    assert interp.env.get('value') == 5
    assert interp.env.get('not_a_partial') is False
    assert interp.env.get('is_ours') is False
