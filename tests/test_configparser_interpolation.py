"""
Regression: configparser.ConfigParser previously had no %(name)s
interpolation support at all (get() and indexing both returned the raw,
un-substituted string), unlike real Python's BasicInterpolation.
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


def test_get_interpolates_reference_in_same_section():
    interp = run(textwrap.dedent("""
    import configparser
    c = configparser.ConfigParser()
    c.read_string('''
    [sec]
    a = 1
    b = %(a)s2
    ''')
    result = c.get("sec", "b")
    """))
    assert interp.env.get("result") == "12"


def test_getitem_also_interpolates():
    interp = run(textwrap.dedent("""
    import configparser
    c = configparser.ConfigParser()
    c.read_string('''
    [sec]
    a = 1
    b = %(a)s2
    ''')
    result = c["sec"]["b"]
    """))
    assert interp.env.get("result") == "12"


def test_percent_percent_escapes_literal_percent():
    interp = run(textwrap.dedent("""
    import configparser
    c = configparser.ConfigParser()
    c.read_string('''
    [sec]
    a = 100%%
    ''')
    result = c.get("sec", "a")
    """))
    assert interp.env.get("result") == "100%"


def test_interpolation_falls_back_to_default_section():
    interp = run(textwrap.dedent("""
    import configparser
    c = configparser.ConfigParser()
    c.read_string('''
    [DEFAULT]
    base = root

    [sec]
    path = %(base)s/sub
    ''')
    result = c.get("sec", "path")
    """))
    assert interp.env.get("result") == "root/sub"
