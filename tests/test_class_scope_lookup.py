"""Regression tests: class-body namespaces are not enclosing closure scopes.

CPython hides a class body's own namespace from code nested inside it:
methods, lambdas, nested class bodies, and comprehension bodies cannot see
class variables as bare names (only `self.<name>` / `Class.<name>`), while
code evaluated directly in the class body (later statements, default
argument expressions, decorators, base expressions, and a comprehension's
outermost iterable) still can.

EL created the class body's Env as a plain parent link, so methods and
other nested scopes resolved bare names against the class namespace. This
e.g. let `class C: a = 10; def m(): return a` return 10 instead of raising
NameError, and let `[a for _ in range(1)]` inside a class body see class
var `a` even though only the iterable expression may.
"""
import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(textwrap.dedent(code)).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_method_cannot_see_class_variable_bare_name():
    interp = run_code("""
class C:
    a = 10
    def m():
        return a
result = "none"
try:
    C().m()
except NameError:
    result = "nameerror"
""")
    assert interp.env.get("result") == "nameerror"


def test_class_body_statements_still_see_earlier_class_vars():
    interp = run_code("""
class C:
    a = 10
    b = a + 1
    def m():
        return self.a
res = C().m()
""")
    assert interp.env.get("C").attrs["b"] == 11
    assert interp.env.get("res") == 10


def test_class_body_default_argument_sees_class_variable():
    interp = run_code("""
class C:
    a = 10
    def m(x=a):
        return x
res = C().m()
""")
    assert interp.env.get("res") == 10


def test_lambda_in_class_body_cannot_see_class_variable():
    interp = run_code("""
class C:
    a = 5
    f = lambda: a
result = "none"
try:
    C.f()
except NameError:
    result = "nameerror"
""")
    assert interp.env.get("result") == "nameerror"


def test_comprehension_body_cannot_see_class_variable():
    interp = run_code("""
result = "none"
try:
    class C:
        a = 10
        b = [a for _ in range(2)]
except NameError:
    result = "nameerror"
""")
    assert interp.env.get("result") == "nameerror"


def test_comprehension_outer_iterable_sees_class_variable():
    interp = run_code("""
class C:
    a = [1, 2]
    b = [x for x in a]
""")
    assert interp.env.get("C").attrs["b"] == [1, 2]


def test_nested_class_body_cannot_see_outer_class_variable():
    interp = run_code("""
result = "none"
try:
    class C:
        x = 1
        class D:
            y = x
except NameError:
    result = "nameerror"
""")
    assert interp.env.get("result") == "nameerror"


def test_method_sees_enclosing_function_local_through_class_body():
    interp = run_code("""
def outer():
    x = 7
    class C:
        def m():
            return x
    return C().m()
res = outer()
""")
    assert interp.env.get("res") == 7


def test_method_sees_global_when_class_body_shadows_name():
    interp = run_code("""
x = "global"
class C:
    x = "class"
    def m():
        return x
res = C().m()
""")
    assert interp.env.get("res") == "global"
