import pytest

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, RuntimeErrorEL

def run(code: str):
    toks = Lexer(code).lex()
    parser = Parser(toks)
    tree = parser.parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_basic_kwargs_capture():
    code = """

def foo(a, b=2, *rest, **kw):
    captured = [a, b, rest, kw]
    return captured

res = foo(1, 3, 4, 5, c=10, d=20)
"""
    interp = run(code)
    res = interp.env.get('res')
    assert res[0] == 1
    assert res[1] == 3
    assert res[2] == (4, 5)
    assert res[3] == {'c':10,'d':20}


def test_kwargs_only_capture():
    code = """

def foo(**kw):
    return kw

res = foo(c=1,d=2)
"""
    interp = run(code)
    assert interp.env.get('res') == {'c':1,'d':2}


def test_unexpected_keyword():
    code = """

def foo(a):
    pass

foo(a=1,b=2)
"""
    with pytest.raises(RuntimeErrorEL):
        run(code)


def test_duplicate_keyword():
    code = """

def foo(a):
    pass

foo(a=1,a=2)
"""
    with pytest.raises(RuntimeErrorEL):
        run(code)


def test_traceback_shows_stack():
    code = """

def inner(x):
    assert x > 0, "x must be positive"

def outer(y):
    inner(y)

outer(-1)
"""
    with pytest.raises(RuntimeErrorEL) as ei:
        run(code)
    text = str(ei.value)
    assert 'Traceback (most recent call last):' in text
    assert 'in outer' in text
    assert 'in inner' in text


def test_keyword_only_params_after_vararg():
    code = """
def f(*args, key=0):
    return [args, key]
r = f(1, 2, key=5)
"""
    interp = run(code)
    assert interp.env.get("r") == [(1, 2), 5]


def test_keyword_only_param_default_after_vararg():
    code = """
def f(*args, key=0):
    return [args, key]
r = f(1, 2, 3)
"""
    interp = run(code)
    assert interp.env.get("r") == [(1, 2, 3), 0]


def test_keyword_only_param_with_kwvar_after_vararg():
    code = """
def f(*args, key=0, **kw):
    return [args, key, kw]
r = f(1, 2, key=5, extra=9)
"""
    interp = run(code)
    assert interp.env.get("r") == [(1, 2), 5, {"extra": 9}]
