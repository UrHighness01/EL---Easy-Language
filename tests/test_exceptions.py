import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, UserExceptionEL


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_raise_basic():
    code = """

raise 42
"""
    with pytest.raises(UserExceptionEL):
        run(code)


def test_try_except_catches():
    code = """

try:
    raise "boom"
except e:
    msg = e
"""
    interp = run(code)
    assert interp.env.get('msg') == "boom"


def test_try_finally_runs():
    code = """

flag = 0
try:
    raise 1
except x:
    flag = 1
finally:
    flag = flag + 10
"""
    interp = run(code)
    assert interp.env.get('flag') == 11


def test_try_else_runs():
    code = """

x = 0
try:
    y = 1
except e:
    x = -1
else:
    x = 5
"""
    interp = run(code)
    assert interp.env.get('x') == 5
