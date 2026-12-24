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


def _run_ffi_backed(src: str, monkeypatch):
    # tests/conftest.py defaults EL_PURE_STDLIB=1 for the whole session, so
    # the plain run() helper above actually exercises el/pure_stdlib/operator.el,
    # not the FFI-backed el/stdlib/operator.py these regression tests target.
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    return run(src)


def test_operator_attrgetter_on_el_instance(monkeypatch):
    # Regression test: the default (FFI-backed) operator.attrgetter used
    # to delegate straight to Python's own operator.attrgetter, which
    # calls real getattr() on whatever it receives - but el_to_python
    # flattens an ELInstance into a plain dict of fields first, so
    # `dict` had no attribute 'x' and this always crashed.
    interp = _run_ffi_backed("""
    import operator
    class Point:
        def __init__(x, y):
            self.x = x
            self.y = y
    p = Point(3, 4)
    r = operator.attrgetter('x')(p)
    """, monkeypatch)
    assert interp.env.get('r') == 3


def test_operator_attrgetter_multiple_and_dotted(monkeypatch):
    interp = _run_ffi_backed("""
    import operator
    class Inner:
        def __init__(v):
            self.v = v
    class Outer:
        def __init__(inner):
            self.inner = inner
    o = Outer(Inner(9))
    both = operator.attrgetter('inner', 'inner.v')(o)
    """, monkeypatch)
    assert interp.env.get('both') == (interp.env.get('o').fields['inner'], 9)


def test_operator_attrgetter_sort_key(monkeypatch):
    interp = _run_ffi_backed("""
    import operator
    class P:
        def __init__(x):
            self.x = x
    pts = [P(3), P(1), P(2)]
    smallest = sorted(pts, key=operator.attrgetter('x'))[0].x
    """, monkeypatch)
    assert interp.env.get('smallest') == 1


def test_operator_methodcaller_on_el_instance(monkeypatch):
    interp = _run_ffi_backed("""
    import operator
    class Greeter:
        def greet(name):
            return "hi " + name
    caller = operator.methodcaller("greet", "bob")
    r = caller(Greeter())
    """, monkeypatch)
    assert interp.env.get('r') == "hi bob"


def test_operator_methodcaller_builtin_str(monkeypatch):
    interp = _run_ffi_backed("""
    import operator
    r = operator.methodcaller("upper")("hi")
    """, monkeypatch)
    assert interp.env.get('r') == "HI"


def test_pure_operator_attrgetter_dotted(monkeypatch):
    # Regression test for the pure_stdlib overlay (el/pure_stdlib/operator.el),
    # which is what the test suite's default EL_PURE_STDLIB=1 actually exercises:
    # attrgetter('a.b') used to call getattr(obj, 'a.b') literally instead of
    # splitting on '.', so any dotted attrgetter path always raised.
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = run("""
    import operator
    class Inner:
        def __init__(v):
            self.v = v
    class Outer:
        def __init__(inner):
            self.inner = inner
    o = Outer(Inner(9))
    v = operator.attrgetter('inner.v')(o)
    """)
    assert interp.env.get('v') == 9
