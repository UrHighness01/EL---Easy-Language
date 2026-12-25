"""Regression test: SomeClass.__init__ and SomeClass.__init_subclass__
should always be reachable as class attributes, even when no class in
the MRO defines its own - real Python falls back to the inherited
object builtins there. Previously this raised a bogus AttributeError
for __init__ (only __init_subclass__ had no such gap before, since a
different code path already handled it for the super()-call case, but
not for direct attribute access on a class with none of these
defined at all).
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


def test_init_accessible_on_class_with_no_custom_init():
    interp = run_code("""
class A:
    pass

inst = A.__new__(A)
A.__init__(inst)
result = type(inst).__name__
""")
    assert interp.env.values["result"] == "A"


def test_init_subclass_accessible_on_class_with_none_defined():
    interp = run_code("""
class NoSub:
    pass

hook = NoSub.__init_subclass__
hook()
ok = true
""")
    assert interp.env.values["ok"] is True
