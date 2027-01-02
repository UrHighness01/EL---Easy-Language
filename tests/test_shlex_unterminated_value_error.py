"""
Regression test: shlex.split() on unterminated quotes / a trailing
lone backslash previously raised a bare string instead of a catchable
ValueError (unlike real Python's shlex.split, which raises ValueError:
No closing quotation / No escaped character).
"""
import os
import textwrap
import pytest

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


@pytest.fixture(autouse=True)
def _force_pure_stdlib():
    old = os.environ.get("EL_PURE_STDLIB")
    os.environ["EL_PURE_STDLIB"] = "1"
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


def test_unterminated_single_quote_raises_catchable_value_error():
    interp = run(textwrap.dedent("""
    import shlex
    caught = false
    msg = ""
    try:
        shlex.split("'unterminated")
    except ValueError as e:
        caught = true
        msg = str(e)
    """))
    assert interp.env.get('caught') is True
    assert "closing quotation" in interp.env.get('msg').lower()


def test_trailing_lone_backslash_raises_catchable_value_error():
    interp = run(textwrap.dedent("""
    import shlex
    caught = false
    try:
        shlex.split("a\\\\")
    except ValueError as e:
        caught = true
    """))
    assert interp.env.get('caught') is True
