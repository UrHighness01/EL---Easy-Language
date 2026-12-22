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
