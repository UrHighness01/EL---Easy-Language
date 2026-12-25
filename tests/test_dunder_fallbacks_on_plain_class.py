"""Regression test: SomeClass.__repr__/__str__/__eq__/__ne__/__hash__
should always be reachable as class attributes, even when no class in
the MRO defines its own - real Python falls back to the inherited
object builtins there. Previously these raised a bogus AttributeError.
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


def test_repr_fallback_on_plain_class():
    interp = run_code("""
class A:
    pass

a = A()
r = A.__repr__(a)
""")
    assert interp.env.values["r"].startswith("<A object at")


def test_eq_fallback_identity_semantics():
    interp = run_code("""
class A:
    pass

a = A()
b = A()
same = A.__eq__(a, a)
diff = A.__eq__(a, b)
"""
                       )
    assert interp.env.values["same"] is True
    assert interp.env.values["diff"] is NotImplemented


def test_hash_fallback_is_int():
    interp = run_code("""
class A:
    pass

a = A()
h = A.__hash__(a)
""")
    assert isinstance(interp.env.values["h"], int)


def test_ne_fallback_identity_semantics():
    interp = run_code("""
class A:
    pass

a = A()
b = A()
same = A.__ne__(a, a)
diff = A.__ne__(a, b)
""")
    assert interp.env.values["same"] is False
    assert interp.env.values["diff"] is NotImplemented
