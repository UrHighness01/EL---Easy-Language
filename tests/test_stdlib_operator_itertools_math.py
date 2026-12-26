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


def test_heapq_nlargest_nsmallest_key_ffi(monkeypatch):
    # Regression test: the FFI-backed heapq.nlargest/nsmallest didn't even
    # accept a 'key' keyword argument at all.
    interp = _run_ffi_backed("""
    import heapq
    class P:
        def __init__(x):
            self.x = x
    pts = [P(3), P(1), P(2)]
    largest = [p.x for p in heapq.nlargest(2, pts, key=lambda p: p.x)]
    smallest = [p.x for p in heapq.nsmallest(2, pts, key=lambda p: p.x)]
    """, monkeypatch)
    assert interp.env.get('largest') == [3, 2]
    assert interp.env.get('smallest') == [1, 2]


def test_heapq_nlargest_nsmallest_key_pure():
    interp = run("""
    import heapq
    class P:
        def __init__(x):
            self.x = x
    pts = [P(3), P(1), P(2)]
    largest = [p.x for p in heapq.nlargest(2, pts, key=lambda p: p.x)]
    smallest = [p.x for p in heapq.nsmallest(2, pts, key=lambda p: p.x)]
    """)
    assert interp.env.get('largest') == [3, 2]
    assert interp.env.get('smallest') == [1, 2]


def test_itertools_takewhile_dropwhile_filterfalse_on_el_lambda_ffi(monkeypatch):
    # Regression test: the FFI-backed itertools.takewhile/dropwhile/
    # filterfalse/groupby handed an EL lambda straight to Python's own
    # itertools, which calls it as plain_fn(x) - crashing on EL's
    # (interp, args) calling convention.
    interp = _run_ffi_backed("""
    import itertools
    taken = list(itertools.takewhile(lambda x: x < 5, [1, 2, 6, 3]))
    dropped = list(itertools.dropwhile(lambda x: x < 5, [1, 2, 6, 3]))
    kept = list(itertools.filterfalse(lambda x: x % 2 == 0, [1, 2, 3, 4]))
    grouped = [(k, list(g)) for k, g in itertools.groupby([1, 1, 2, 3, 3], key=lambda x: x)]
    """, monkeypatch)
    assert interp.env.get('taken') == [1, 2]
    assert interp.env.get('dropped') == [6, 3]
    assert interp.env.get('kept') == [1, 3]
    assert interp.env.get('grouped') == [(1, [1, 1]), (2, [2]), (3, [3, 3])]


def test_math_floor_ceil_trunc_dispatch_dunders():
    # Regression test: the FFI-backed math.floor/ceil/trunc flattened an
    # ELInstance to a dict before calling Python's math, failing with
    # "must be real number, not dict" even when the class defined
    # __floor__/__ceil__/__trunc__ (the pure math.el already dispatched them).
    interp = run("""
    import math
    class V:
        def __init__(x):
            self.x = x
        def __floor__():
            return 10
        def __ceil__():
            return 20
        def __trunc__():
            return 30
    v = V(1)
    a = math.floor(v)
    b = math.ceil(v)
    c = math.trunc(v)
    d = math.floor(3.7)
    e = math.ceil(3.2)
    f = math.trunc(-3.7)
    """)
    assert interp.env.get('a') == 10
    assert interp.env.get('b') == 20
    assert interp.env.get('c') == 30
    assert interp.env.get('d') == 3
    assert interp.env.get('e') == 4
    assert interp.env.get('f') == -3


def test_itertools_batched():
    # Regression test: itertools.batched (Python 3.12+) was missing
    # entirely.
    interp = run("""
    import itertools
    r1 = list(itertools.batched([1, 2, 3, 4, 5], 2))
    caught = false
    try:
        list(itertools.batched([1, 2, 3], 2, strict=true))
    except ValueError:
        caught = true
    """)
    assert interp.env.get('r1') == [(1, 2), (3, 4), (5,)]
    assert interp.env.get('caught') is True


def test_itertools_accumulate_with_el_function():
    # Regression test: accumulate(iterable, func) passed an EL
    # lambda/Function directly to Python's itertools.accumulate, which
    # calls it as plain_fn(a, b) - the wrong calling convention for an
    # EL Function object ("object of type 'int' has no len()" or
    # similar), unlike takewhile/dropwhile/groupby which already wrap
    # their callbacks.
    interp = run("""
    import itertools
    r = list(itertools.accumulate([1, 2, 3, 4], lambda a, b: a * b))
    """)
    assert interp.env.get('r') == [1, 2, 6, 24]


def test_itertools_chain_preserves_elinstance_identity(monkeypatch):
    """Regression test: itertools.chain()/islice()/combinations()/
    permutations()/product()/compress()/groupby()/tee()/etc.'s generic
    FFI argument conversion flattened every ELInstance in the input
    iterable(s) into a plain dict of its fields before the real
    itertools function ever ran, so iterating the result always gave
    back lossy dict copies instead of the real objects.
    """
    interp = _run_ffi_backed("""
    import itertools
    class Pt:
        def __init__(x):
            self.x = x
    pts = [Pt(1), Pt(2), Pt(3)]
    chained = list(itertools.chain(pts, [Pt(4)]))
    cls_names = [type(p).__name__ for p in chained]
    """, monkeypatch)
    assert interp.env.get('cls_names') == ["Pt", "Pt", "Pt", "Pt"]


def test_itertools_combinations_preserves_elinstance_identity(monkeypatch):
    interp = _run_ffi_backed("""
    import itertools
    class Pt:
        def __init__(x):
            self.x = x
    pts = [Pt(1), Pt(2), Pt(3)]
    first_combo = list(itertools.combinations(pts, 2))[0]
    cls_names = [type(p).__name__ for p in first_combo]
    """, monkeypatch)
    assert interp.env.get('cls_names') == ["Pt", "Pt"]


def test_itertools_islice_preserves_elinstance_identity(monkeypatch):
    interp = _run_ffi_backed("""
    import itertools
    class Pt:
        def __init__(x):
            self.x = x
    pts = [Pt(1), Pt(2), Pt(3)]
    sliced = list(itertools.islice(pts, 2))
    cls_names = [type(p).__name__ for p in sliced]
    """, monkeypatch)
    assert interp.env.get('cls_names') == ["Pt", "Pt"]


def test_itertools_tee_preserves_elinstance_identity(monkeypatch):
    interp = _run_ffi_backed("""
    import itertools
    class Pt:
        def __init__(x):
            self.x = x
    pts = [Pt(1), Pt(2)]
    t1, t2 = itertools.tee(pts)
    cls_names = [type(p).__name__ for p in list(t1)]
    """, monkeypatch)
    assert interp.env.get('cls_names') == ["Pt", "Pt"]
