"""Regression test: several places in the interpreter build a bound
copy of a Function by hand (classmethod binding, super() classmethod
lookup, __init_subclass__'s hook call) instead of through the shared
bind_function() helper, and historically only copied _default_exprs -
never vararg/kwvar/kwonly_count. So any such method declared with
*args/**kwargs lost its vararg/kwvar capture entirely, breaking with
"undefined variable" for the vararg/kwvar name inside the body.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_init_subclass_kwargs_vararg():
    interp = run_code("""
class Base:
    def __init_subclass__(**kwargs):
        captured.append(kwargs)

captured = []
class Child(Base):
    pass

result = captured[0]
""")
    assert interp.env.get("result") == {}


def test_classmethod_with_vararg():
    interp = run_code("""
class Foo:
    @classmethod
    def make(*args):
        return args

result = Foo.make(1, 2, 3)
""")
    assert interp.env.get("result") == (1, 2, 3)


def test_super_classmethod_with_vararg():
    interp = run_code("""
class Base:
    @classmethod
    def make(*args):
        return args

class Child(Base):
    @classmethod
    def make(*args):
        return super().make(*args)

result = Child.make(1, 2, 3)
""")
    assert interp.env.get("result") == (1, 2, 3)
