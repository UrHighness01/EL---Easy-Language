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


def test_operator_add():
    interp = run("import operator\nr = operator.add(1, 2)\n")
    assert interp.env.get('r') == 3


def test_operator_comparisons():
    interp = run("""
    import operator
    a = operator.lt(1, 2)
    b = operator.eq(1, 1)
    c = operator.contains([1, 2, 3], 2)
    """)
    assert interp.env.get('a') is True
    assert interp.env.get('b') is True
    assert interp.env.get('c') is True


def test_operator_with_reduce():
    interp = run("""
    import operator
    from functools import reduce
    r = reduce(operator.add, [1, 2, 3, 4])
    """)
    assert interp.env.get('r') == 10


def test_itertools_pairwise():
    interp = run("""
    from itertools import pairwise
    r = list(pairwise([1, 2, 3, 4]))
    """)
    assert interp.env.get('r') == [(1, 2), (2, 3), (3, 4)]


def test_itertools_pairwise_empty():
    interp = run("""
    from itertools import pairwise
    r = list(pairwise([]))
    """)
    assert interp.env.get('r') == []


def test_itertools_starmap_with_lambda():
    # starmap(func, iterable) star-unpacks each tuple as func(*args),
    # which an EL Function object doesn't accept directly (it expects
    # the (interp, args) calling convention) - this used to fail with
    # a confusing "object of type 'int' has no len()" error.
    interp = run("""
    from itertools import starmap
    r = list(starmap(lambda a, b: a + b, [(1, 2), (3, 4)]))
    """)
    assert interp.env.get('r') == [3, 7]


def test_itertools_starmap_with_named_function():
    interp = run("""
    from itertools import starmap
    def add(a, b):
        return a + b
    r = list(starmap(add, [(1, 2), (3, 4)]))
    """)
    assert interp.env.get('r') == [3, 7]


def test_math_gcd_variadic():
    interp = run("import math\nr = math.gcd(12, 18, 24)\n")
    assert interp.env.get('r') == 6


def test_math_lcm_variadic():
    interp = run("import math\nr = math.lcm(4, 6, 8)\n")
    assert interp.env.get('r') == 24
