"""Regression test: the dir() builtin was missing entirely - calling it
raised "Undefined variable 'dir'", even though dispatching a custom
__dir__ follows the same pattern already used for vars()/len()/etc.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_dir_dispatches_custom_dunder_dir():
    interp = run("""
class WithDir:
    def __dir__():
        return ["a", "b", "c"]
result = dir(WithDir())
""")
    assert interp.env.get("result") == ["a", "b", "c"]


def test_dir_without_dunder_lists_fields_and_methods():
    interp = run("""
class Plain:
    def __init__(x):
        self.x = x
    def method():
        return self.x
p = Plain(5)
result = dir(p)
""")
    result = interp.env.get("result")
    assert "x" in result
    assert "method" in result
    assert result == sorted(result)


def test_dir_on_python_value():
    interp = run("""
result = "upper" in dir("hello")
""")
    assert interp.env.get("result") is True
