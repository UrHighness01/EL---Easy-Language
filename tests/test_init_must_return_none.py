"""Regression test: __init__ returning a non-None value must raise
TypeError, matching real Python (`return 5` inside __init__ raises
"__init__() should return None, not 'int'") - EL previously just
discarded whatever __init__ returned, silently constructing the
instance anyway.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_init_returning_non_none_raises_type_error():
    interp = run("""
class Bad:
    def __init__():
        return 5

caught = ""
try:
    Bad()
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.get("caught") == "__init__() should return None, not 'int'"


def test_init_returning_none_explicitly_still_works():
    interp = run("""
class Fine:
    def __init__(v):
        self.v = v
        return null

f = Fine(5)
result = f.v
""")
    assert interp.env.get("result") == 5


def test_init_with_no_return_statement_still_works():
    interp = run("""
class Plain:
    def __init__(v):
        self.v = v

p = Plain(10)
result = p.v
""")
    assert interp.env.get("result") == 10
