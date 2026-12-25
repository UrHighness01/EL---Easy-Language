"""Regression tests for PEP 695 generic syntax (`def f[T](...)`,
`class C[T]:`), plus the PEP 614 relaxed decorator grammar
(`@(expr)`).

`[T]` right after a def/class name was an outright parse error
(EL had no generics/type-parameter support at all). The fix
parses-and-discards it like EL already does for `Generic[T]` base
subscripts, while binding each type-parameter name to itself (the
same no-op `typing.TypeVar(name)` already returns) so annotations
referencing it don't raise Undefined variable.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_generic_function_basic():
    interp = run("""
def first(items):
    return items[0]
result = first([1, 2, 3])
""")
    assert interp.env.get("result") == 1


def test_generic_function_with_bracket_syntax():
    interp = run("""
def first[T](items):
    return items[0]
result = first([1, 2, 3])
""")
    assert interp.env.get("result") == 1


def test_generic_class_with_bracket_syntax():
    interp = run("""
class Stack[T]:
    def __init__():
        self.items = []
    def push(item):
        self.items.append(item)
    def pop():
        return self.items.pop()

st = Stack()
st.push(1)
st.push(2)
popped = st.pop()
""")
    assert interp.env.get("popped") == 2


def test_generic_function_type_param_usable_in_annotations():
    interp = run("""
def first[T](items: list[T]) -> T:
    return items[0]
result = first([1, 2, 3])
""")
    assert interp.env.get("result") == 1


def test_generic_class_multiple_type_params_with_bound_and_variadic():
    interp = run("""
class Pair[K, V]:
    def __init__(k: K, v: V):
        self.k = k
        self.v = v

p = Pair(1, "x")
k = p.k
v = p.v

def f[T: int](x: T) -> T:
    return x
n = f(5)

def h[*Ts](*args: Ts):
    return args
t = h(1, 2, 3)
""")
    assert interp.env.get("k") == 1
    assert interp.env.get("v") == "x"
    assert interp.env.get("n") == 5
    assert interp.env.get("t") == (1, 2, 3)


def test_pep614_relaxed_decorator_grammar():
    interp = run("""
def make_deco(name):
    def deco(fn):
        return fn
    return deco

registry = {"a": make_deco("a")}

@(registry["a"])
def g():
    return 42

result = g()
""")
    assert interp.env.get("result") == 42
