"""
Regression test: repr() of a bound instance method previously dropped
that it was bound and which instance it belonged to, printing
"<function m>" instead of CPython's
"<bound method ClassName.method of <ClassName object at 0x...>>".
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_bound_method_repr_matches_cpython_format():
    code = textwrap.dedent("""
    class C:
        def m():
            pass
    c = C()
    r = repr(c.m)
    """)
    interp = run_code(code)
    r = interp.env.get("r")
    assert r.startswith("<bound method C.m of <C object at 0x")
    assert r.endswith(">")


def test_plain_function_repr_includes_name_and_address():
    code = textwrap.dedent("""
    def f():
        pass
    r = repr(f)
    """)
    interp = run_code(code)
    r = interp.env.get("r")
    assert r.startswith("<function f at 0x")
