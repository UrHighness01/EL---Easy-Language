"""Regression tests: implicit ``__class__`` closure cell in class bodies.

CPython binds bare ``__class__`` inside any function/lambda defined in a
class body to the class being defined (it is a closure cell filled once the
class object exists). Nested functions, lambdas, comprehensions and
generators inside methods inherit that cell. The class body itself cannot
see ``__class__`` (the cell is unbound while the body runs), and assignments
or global/nonlocal declarations for ``__class__`` inside a function body
take precedence over the implicit cell.

EL had no bare ``__class__`` binding at all, so such methods raised
"Undefined variable '__class__'".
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


def test_bare_dunder_class_in_method():
    interp = run_code("""
class C:
    def m():
        return __class__.__name__
res = C().m()
""")
    assert interp.env.get("res") == "C"


def test_inherited_method_binds_defining_class():
    interp = run_code("""
class C:
    def m():
        return __class__.__name__
class D(C):
    pass
res = D().m()
""")
    assert interp.env.get("res") == "C"


def test_dunder_class_identity():
    interp = run_code("""
class C:
    def m():
        return __class__ is C
res = C().m()
""")
    assert interp.env.get("res") is True


def test_class_body_cannot_see_dunder_class():
    interp = run_code("""
result = "none"
try:
    class C:
        x = __class__
except NameError:
    result = "nameerror"
""")
    assert interp.env.get("result") == "nameerror"


def test_method_default_argument_cannot_see_dunder_class():
    interp = run_code("""
result = "none"
try:
    class C:
        def m(v=__class__):
            return v
except NameError:
    result = "nameerror"
""")
    assert interp.env.get("result") == "nameerror"


def test_nested_function_and_lambda_in_method_see_dunder_class():
    interp = run_code("""
class C:
    def m():
        def inner():
            return __class__.__name__
        return [inner(), (lambda: __class__.__name__)()]
res = C().m()
""")
    assert interp.env.get("res") == ["C", "C"]


def test_comprehension_and_genexpr_in_method_see_dunder_class():
    interp = run_code("""
class C:
    def m():
        a = [__class__.__name__ for _ in range(1)]
        b = list(__class__.__name__ for _ in range(1))
        return a + b
res = C().m()
""")
    assert interp.env.get("res") == ["C", "C"]


def test_lambda_assigned_in_class_body_sees_dunder_class():
    interp = run_code("""
class C:
    f = lambda: __class__.__name__
res = C.f()
""")
    assert interp.env.get("res") == "C"


def test_def_inside_loop_in_class_body_sees_dunder_class():
    interp = run_code("""
class C:
    for i in range(1):
        def m():
            return __class__.__name__
res = C().m()
""")
    assert interp.env.get("res") == "C"


def test_classmethod_staticmethod_property_see_dunder_class():
    interp = run_code("""
class C:
    @staticmethod
    def s():
        return __class__.__name__
    @classmethod
    def c():
        return __class__.__name__
    @property
    def p():
        return __class__.__name__
res = [C.s(), C.c(), C().p]
""")
    assert interp.env.get("res") == ["C", "C", "C"]


def test_nested_class_method_binds_innermost_class():
    interp = run_code("""
class C:
    class D:
        def m():
            return __class__.__name__
res = C.D().m()
""")
    assert interp.env.get("res") == "D"


def test_class_body_inside_method_sees_enclosing_method_dunder_class():
    interp = run_code("""
class C:
    def m():
        class D:
            x = __class__.__name__
        return D.x
res = C().m()
""")
    assert interp.env.get("res") == "C"


def test_generator_method_sees_dunder_class():
    interp = run_code("""
class C:
    def m():
        yield __class__.__name__
res = list(C().m())
""")
    assert interp.env.get("res") == ["C"]


def test_async_generator_method_sees_dunder_class():
    interp = run_code("""
import asyncio

class C:
    async def m():
        yield __class__.__name__

async def main():
    out = []
    async for x in C().m():
        out.append(x)
    return out

res = asyncio.run(main())
""")
    assert interp.env.get("res") == ["C"]


def test_local_assignment_to_dunder_class_shadows_cell():
    interp = run_code("""
class C:
    def m():
        __class__ = 5
        return __class__
res = C().m()
""")
    assert interp.env.get("res") == 5


def test_read_before_local_dunder_class_assignment_is_unbound_local():
    interp = run_code("""
class C:
    def m():
        try:
            x = __class__
        except UnboundLocalError:
            r = "unbound"
        __class__ = 5
        return [r, __class__]
res = C().m()
""")
    assert interp.env.get("res") == ["unbound", 5]


def test_global_dunder_class_declaration_uses_global():
    interp = run_code("""
__class__ = "glob"
class C:
    def m():
        global __class__
        return __class__
res = C().m()
""")
    assert interp.env.get("res") == "glob"


def test_class_attribute_dunder_class_shadowed_by_cell():
    interp = run_code("""
class C:
    __class__ = 7
    def m():
        return __class__.__name__
res = C().m()
attr = C.__dict__["__class__"]
""")
    assert interp.env.get("res") == "C"
    assert interp.env.get("attr") == 7


def test_function_defined_outside_class_does_not_get_cell():
    interp = run_code("""
def m():
    return __class__.__name__
class C:
    f = m
result = "none"
try:
    C.f()
except NameError:
    result = "nameerror"
""")
    assert interp.env.get("result") == "nameerror"


def test_two_classes_have_distinct_cells():
    interp = run_code("""
class A:
    def m():
        return __class__.__name__
class B:
    def m():
        return __class__.__name__
res = [A().m(), B().m()]
""")
    assert interp.env.get("res") == ["A", "B"]


def test_lambda_in_comprehension_in_class_body_sees_dunder_class():
    interp = run_code("""
class C:
    fs = [(lambda: __class__.__name__) for _ in range(1)]
res = C.fs[0]()
""")
    assert interp.env.get("res") == "C"
