"""Regression tests for true lazy (suspendable) generator execution.

Generators previously ran their whole body eagerly up front, collecting all
yields into a list and replaying them. That made infinite generators hang
forever even when the consumer only wanted a few values, and broke proper
send()/throw()/close() semantics. These tests cover the thread-based
coroutine rewrite.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_infinite_generator_bounded_consumption():
    code = textwrap.dedent("""
    def counter():
        i = 0
        while true:
            yield i
            i = i + 1

    result = []
    for x in counter():
        result.append(x)
        if len(result) == 5:
            break
    r = result
    """)
    interp = run_code(code)
    assert interp.env.get("r") == [0, 1, 2, 3, 4]


def test_list_builtin_on_generator():
    code = textwrap.dedent("""
    def gen():
        yield 1
        yield 2
        yield 3
    r = list(gen())
    """)
    interp = run_code(code)
    assert interp.env.get("r") == [1, 2, 3]


def test_plain_next_raises_stopiteration():
    code = textwrap.dedent("""
    def gen():
        yield 1
    g = gen()
    next(g)
    caught = false
    try:
        next(g)
    except StopIteration:
        caught = true
    r = caught
    """)
    interp = run_code(code)
    assert interp.env.get("r") is True


def test_bound_next_method_raises_stopiteration():
    code = textwrap.dedent("""
    def gen():
        yield 1
    g = gen()
    next(g)
    caught = false
    try:
        g.__next__()
    except StopIteration:
        caught = true
    r = caught
    """)
    interp = run_code(code)
    assert interp.env.get("r") is True


def test_send_resumes_and_sets_value():
    code = textwrap.dedent("""
    def echo():
        x = yield 1
        yield x
    g = echo()
    first = next(g)
    second = g.send(10)
    r = [first, second]
    """)
    interp = run_code(code)
    assert interp.env.get("r") == [1, 10]


def test_send_on_exhausted_generator_raises_stopiteration():
    code = textwrap.dedent("""
    def gen():
        yield 1
    g = gen()
    next(g)
    caught = false
    try:
        g.send(5)
    except StopIteration:
        caught = true
    r = caught
    """)
    interp = run_code(code)
    assert interp.env.get("r") is True


def test_close_stops_generator_without_error():
    code = textwrap.dedent("""
    def gen():
        yield 1
        yield 2
    g = gen()
    next(g)
    g.close()
    r = true
    """)
    interp = run_code(code)
    assert interp.env.get("r") is True


def test_throw_caught_inside_generator():
    code = textwrap.dedent("""
    def gen():
        try:
            yield 1
        except ValueError:
            yield 99
    g = gen()
    next(g)
    r = g.throw(ValueError)
    """)
    interp = run_code(code)
    assert interp.env.get("r") == 99


def test_throw_uncaught_propagates_to_caller():
    code = textwrap.dedent("""
    def gen():
        yield 1
    g = gen()
    next(g)
    caught = false
    try:
        g.throw(ValueError)
    except ValueError:
        caught = true
    r = caught
    """)
    interp = run_code(code)
    assert interp.env.get("r") is True


def test_for_loop_consumes_generator_lazily():
    code = textwrap.dedent("""
    def gen():
        yield 1
        yield 2
        yield 3
    result = []
    for x in gen():
        result.append(x)
    r = result
    """)
    interp = run_code(code)
    assert interp.env.get("r") == [1, 2, 3]


def test_loop_variable_survives_yield_in_same_iteration():
    # A real bug: _do_yield restored the generator's top-level local_env
    # on resume instead of whatever scope (e.g. a for-loop's per-iteration
    # env) was actually active at the point of the yield, so code after
    # a yield inside a for-loop body couldn't see its own loop variable.
    code = textwrap.dedent("""
    def gen():
        for x in [1, 2]:
            yield x
            y = x + 100
            yield y
    r = list(gen())
    """)
    interp = run_code(code)
    assert interp.env.get("r") == [1, 101, 2, 102]


def test_generator_with_vararg_and_keyword_only_params():
    # def f(*args, key=default): - keyword-only params after a vararg -
    # previously mis-dispatched for generator functions specifically
    # (plain functions already handled this correctly).
    code = textwrap.dedent("""
    def gen(*items, n=1):
        yield items
        yield n
    r = list(gen([1, 2], [3, 4], n=9))
    """)
    interp = run_code(code)
    assert interp.env.get("r") == [[[1, 2], [3, 4]], 9]


def test_generator_vararg_with_default_keyword_only_unset():
    code = textwrap.dedent("""
    def gen(*items, n=1):
        yield items
        yield n
    r = list(gen([1, 2], [3, 4]))
    """)
    interp = run_code(code)
    assert interp.env.get("r") == [[[1, 2], [3, 4]], 1]
