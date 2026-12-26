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


def test_heapq_push_pop_order():
    interp = run("""
    import heapq
    h = []
    heapq.heappush(h, 3)
    heapq.heappush(h, 1)
    heapq.heappush(h, 2)
    r = [heapq.heappop(h), heapq.heappop(h), heapq.heappop(h)]
    """)
    assert interp.env.get('r') == [1, 2, 3]


def test_heapq_heapify_mutates_in_place():
    interp = run("""
    import heapq
    h = [3, 1, 2]
    heapq.heapify(h)
    top = heapq.heappop(h)
    """)
    assert interp.env.get('top') == 1


def test_heapq_nlargest_nsmallest():
    interp = run("""
    import heapq
    a = heapq.nlargest(2, [1, 5, 3, 2])
    b = heapq.nsmallest(2, [1, 5, 3, 2])
    """)
    assert interp.env.get('a') == [5, 3]
    assert interp.env.get('b') == [1, 2]


def test_bisect_left_right():
    interp = run("""
    import bisect
    a = bisect.bisect_left([1, 3, 3, 5], 3)
    b = bisect.bisect_right([1, 3, 3, 5], 3)
    """)
    assert interp.env.get('a') == 1
    assert interp.env.get('b') == 3


def test_bisect_insort_mutates_in_place():
    interp = run("""
    import bisect
    l = [1, 3, 5]
    bisect.insort(l, 4)
    r = l
    """)
    assert interp.env.get('r') == [1, 3, 4, 5]


def test_copy_deepcopy_is_independent():
    interp = run("""
    import copy
    a = [1, [2, 3]]
    b = copy.deepcopy(a)
    b[1].append(4)
    r_a = a
    r_b = b
    """)
    assert interp.env.get('r_a') == [1, [2, 3]]
    assert interp.env.get('r_b') == [1, [2, 3, 4]]


def test_copy_shallow_copy_is_different_object():
    interp = run("""
    import copy
    a = [1, 2]
    b = copy.copy(a)
    same_identity = a is b
    equal_value = a == b
    """)
    assert interp.env.get('same_identity') is False
    assert interp.env.get('equal_value') is True


def test_copy_shallow_copy_shares_nested_containers():
    # Regression test: the FFI boundary's python_to_el always rebuilds
    # every nested list into a brand new object, so a "shallow" copy that
    # round-tripped through it silently lost reference identity on its
    # nested containers - mutating the copy's inner list never affected
    # the original's, unlike real Python's copy.copy.
    interp = run("""
    import copy
    a = [1, [2, 3]]
    b = copy.copy(a)
    b[1][0] = 99
    r_a = a
    r_b = b
    """)
    assert interp.env.get('r_a') == [1, [99, 3]]
    assert interp.env.get('r_b') == [1, [99, 3]]


def test_copy_shallow_copy_shares_instance_field_object():
    interp = run("""
    import copy
    class Wrap:
        def __init__(inner):
            self.inner = inner
    w1 = Wrap([1, 2])
    w2 = copy.copy(w1)
    w2.inner.append(3)
    r1 = w1.inner
    r2 = w2.inner
    """)
    assert interp.env.get('r1') == [1, 2, 3]
    assert interp.env.get('r2') == [1, 2, 3]


def test_copy_deepcopy_instance_field_is_independent():
    interp = run("""
    import copy
    class Wrap:
        def __init__(inner):
            self.inner = inner
    w1 = Wrap([1, 2])
    w3 = copy.deepcopy(w1)
    w3.inner.append(99)
    r1 = w1.inner
    r3 = w3.inner
    """)
    assert interp.env.get('r1') == [1, 2]
    assert interp.env.get('r3') == [1, 2, 99]


def test_heapq_bisect_with_el_comparable_instances():
    # Regression test: FFI conversion turned EL class instances into
    # dicts before reaching Python's heapq/bisect, so operations on
    # comparable EL objects failed ("'<' not supported ... dict").
    # Raw-args wrappers now pass EL objects directly, relying on the
    # ELInstance __lt__ bridge.
    interp = run("""
import bisect
import heapq
class N:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v
a = [N(1), N(3), N(5)]
bisect.insort(a, N(4))
sorted_vals = [x.v for x in a]
pos = bisect.bisect_left(a, N(3))

h = [N(5), N(1), N(3)]
heapq.heapify(h)
heapq.heappush(h, N(0))
popped = [heapq.heappop(h).v for _ in range(4)]
big = [x.v for x in heapq.nlargest(2, [N(1), N(5), N(3)], key=lambda x: x.v)]
""")
    assert interp.env.get('sorted_vals') == [1, 3, 4, 5]
    assert interp.env.get('pos') == 1
    assert interp.env.get('popped') == [0, 1, 3, 5]
    assert interp.env.get('big') == [5, 3]


def test_ffi_copy_dispatches_custom_copy_and_deepcopy_dunders(monkeypatch):
    # Regression test: the default (FFI) copy module built ELInstance
    # copies field-by-field without ever checking for a custom
    # __copy__/__deepcopy__ - unlike the pure copy.el, which already
    # dispatched through the __copy_dispatch builtin. This made custom
    # __copy__/__deepcopy__ silently ignored under the default stdlib.
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = run("""
import copy
class C:
    def __init__(v):
        self.v = v
    def __copy__():
        return C(self.v + 100)
    def __deepcopy__(memo):
        return C(self.v + 200)
c = C(5)
r1 = copy.copy(c).v
r2 = copy.deepcopy(c).v
""")
    assert interp.env.get('r1') == 105
    assert interp.env.get('r2') == 205


def test_ffi_bisect_insort_support_key_parameter(monkeypatch):
    # Regression test: the default (FFI) bisect module had no `key=`
    # parameter at all ("bisect() got an unexpected keyword argument
    # 'key'"), despite real Python's bisect module supporting it since
    # 3.10.
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = run("""
    import bisect
    data = [(1, "a"), (3, "b"), (5, "c")]
    idx = bisect.bisect(data, 3, key=lambda t: t[0])
    bisect.insort(data, (4, "d"), key=lambda t: t[0])
    """)
    assert interp.env.get('idx') == 2
    assert interp.env.get('data') == [(1, "a"), (3, "b"), (4, "d"), (5, "c")]
