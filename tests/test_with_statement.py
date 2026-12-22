import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str) -> Interpreter:
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_with_basic_enter_exit_called():
    code = """
class Ctx:
    def __enter__():
        return 42
    def __exit__(exc):
        return null

y = 0
with Ctx() as x:
    y = x + 1
"""
    interp = run(code)
    assert interp.env.get('y') == 43


def test_with_exception_suppressed():
    # __exit__'s body is its own real scope, same as any function -- it
    # must declare `global ok` to write the module-level `ok` rather than
    # just creating its own local shadowing it (this is correct Python
    # scoping; a previous interpreter bug let assignment climb into outer
    # scopes implicitly without `global`, which this test used to rely on).
    code = """
class Ctx:
    def __enter__():
        return 'res'
    def __exit__(exc):
        global ok
        ok = exc['value']
        return true

ok = null
with Ctx() as r:
    raise ValueError('boom')
"""
    interp = run(code)
    assert interp.env.get('ok') == 'boom'


def test_with_exception_propagates_when_not_suppressed():
    code = """
class Ctx:
    def __enter__():
        return 1
    def __exit__(exc):
        return false

with Ctx() as r:
    raise ValueError('boom')
"""
    with pytest.raises(Exception):
        run(code)
