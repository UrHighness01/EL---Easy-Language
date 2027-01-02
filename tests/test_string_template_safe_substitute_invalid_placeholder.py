"""
Regression test: string.Template.safe_substitute() must tolerate malformed
placeholders (a trailing/bare '$' not followed by '$', '{', or an identifier
start, or an unterminated '${') by treating them as literal text, matching
real Python's documented safe_substitute() behavior - instead of raising
ValueError like substitute()/_scan() correctly do.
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


def test_safe_substitute_trailing_dollar_kept_literal():
    interp = run(textwrap.dedent("""
    import string
    t = string.Template("a$")
    result = t.safe_substitute()
    """))
    assert interp.env.get('result') == "a$"


def test_safe_substitute_mixed_valid_and_invalid():
    interp = run(textwrap.dedent("""
    import string
    t = string.Template("$foo a$ $bar")
    result = t.safe_substitute(foo=1, bar=2)
    """))
    assert interp.env.get('result') == "1 a$ 2"


def test_safe_substitute_unterminated_braced():
    interp = run(textwrap.dedent("""
    import string
    t = string.Template("${unterminated")
    result = t.safe_substitute()
    """))
    assert interp.env.get('result') == "${unterminated"


def test_substitute_still_raises_on_same_invalid_input():
    interp = run(textwrap.dedent("""
    import string
    caught = null
    t = string.Template("a$")
    try:
        t.substitute()
    except ValueError as e:
        caught = str(e)
    """))
    assert interp.env.get('caught') is not None
