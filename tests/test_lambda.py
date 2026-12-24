import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    code = textwrap.dedent(src).lstrip('\n')
    prog = Parser(Lexer(code).lex()).parse()
    interp = Interpreter()
    interp.exec(prog)
    return interp


def test_basic_lambda():
    interp = run("""
    f = lambda x: x + 1
    r = f(2)
    """)
    assert interp.env.get('r') == 3


def test_lambda_no_args():
    interp = run("""
    f = lambda: 42
    r = f()
    """)
    assert interp.env.get('r') == 42


def test_lambda_multiple_args():
    interp = run("""
    f = lambda x, y: x + y
    r = f(1, 2)
    """)
    assert interp.env.get('r') == 3


def test_lambda_passed_as_callback():
    interp = run("""
    def apply(fn, v):
        return fn(v)
    r = apply(lambda x: x * 2, 5)
    """)
    assert interp.env.get('r') == 10


def test_lambda_as_sort_key():
    interp = run("""
    r = sorted([3, 1, 2], key=lambda x: -x)
    """)
    assert interp.env.get('r') == [3, 2, 1]


def test_lambda_closes_over_enclosing_scope():
    interp = run("""
    def make_adder(n):
        return lambda x: x + n
    add5 = make_adder(5)
    r = add5(10)
    """)
    assert interp.env.get('r') == 15


def test_lambda_varargs():
    interp = run("""
    f = lambda *args: sum(args)
    r = f(1, 2, 3)
    """)
    assert interp.env.get('r') == 6


def test_immediately_invoked_lambda():
    interp = run("""
    r = (lambda x: x * 2)(21)
    """)
    assert interp.env.get('r') == 42


def test_lambda_ternary_body():
    interp = run("""
    f = lambda x: "even" if x % 2 == 0 else "odd"
    a = f(4)
    b = f(5)
    """)
    assert interp.env.get('a') == "even"
    assert interp.env.get('b') == "odd"


def test_list_sort_method_with_el_lambda_key():
    # list.sort(key=...) is a native Python method; the EL lambda passed as
    # `key` must be wrapped so Python's native sort can call it as a plain
    # callable, rather than crashing on EL's (interp, args) convention.
    interp = run("""
vs = [3, 1, 2]
vs.sort(key=lambda x: -x)
""")
    assert interp.env.get('vs') == [3, 2, 1]


def test_list_sort_method_with_el_defined_function_key():
    interp = run("""
def neg(x):
    return -x
vs = [3, 1, 2]
vs.sort(key=neg)
""")
    assert interp.env.get('vs') == [3, 2, 1]
