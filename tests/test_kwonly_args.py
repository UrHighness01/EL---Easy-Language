"""Tests for keyword-only arguments after bare *.

Python allows: def f(*, x, y=5): ...
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_kwonly_basic():
    interp = run("""
def f(*, x):
    return x
result = f(x=5)
""")
    assert interp.env.get('result') == 5


def test_kwonly_default():
    interp = run("""
def f(*, x=10):
    return x
result = f()
""")
    assert interp.env.get('result') == 10


def test_kwonly_mixed():
    interp = run("""
def f(a, *, b):
    return a + b
result = f(1, b=2)
""")
    assert interp.env.get('result') == 3


def test_kwonly_positional_error():
    interp = run("""
def f(*, x):
    return x
try:
    f(5)
    result = 'no_error'
except TypeError:
    result = 'type_error'
""")
    assert interp.env.get('result') == 'type_error'


def test_kwonly_missing_required_raises_type_error():
    interp = run("""
def f(*, x):
    return x
try:
    f()
    result = 'no_error'
except TypeError:
    result = 'type_error'
""")
    assert interp.env.get('result') == 'type_error'


def test_kwonly_multiple_with_default_in_middle():
    interp = run("""
def f(*, a, b=2, c):
    return [a, b, c]
result = f(a=1, c=3)
""")
    assert interp.env.get('result') == [1, 2, 3]


def test_kwonly_mixed_with_too_many_positional_raises():
    interp = run("""
def f(a, *, b):
    return a + b
try:
    f(1, 2)
    result = 'no_error'
except TypeError:
    result = 'type_error'
""")
    assert interp.env.get('result') == 'type_error'


def test_vararg_still_works_after_bare_star_parser_fix():
    # *rest (vararg) must still be parsed correctly and not misdetected as
    # the bare-'*' keyword-only marker.
    interp = run("""
def f(a, *rest, **kw):
    return [a, rest, kw]
result = f(1, 2, 3, x=4)
""")
    assert interp.env.get('result') == [1, [2, 3], {'x': 4}]
