"""Tests for argument validation in float(), the container constructors
(list/tuple/set/frozenset), reversed(), and sorted().

All of these previously ignored keywords/extra positional arguments or
conflated an explicit null with an omitted argument.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def run_expr(expr: str):
    return run(f"__result__ = {expr}")["__result__"]


def catches_type_error(expr: str) -> bool:
    env = run(f"""
caught = false
try:
    r = {expr}
except TypeError:
    caught = true
""")
    return env["caught"] is True


# ── float() ──────────────────────────────────────────────────────────────────

def test_float_valid_forms_still_work():
    assert run_expr("float()") == 0.0
    assert run_expr("float(1)") == 1.0
    assert run_expr("float('1.5')") == 1.5
    assert run_expr("float(b'2.5')") == 2.5


def test_float_rejects_keywords_and_extra_positional_args():
    assert catches_type_error("float(x=1)")
    assert catches_type_error("float(1, 2)")
    assert catches_type_error("float(1, unknown=2)")


def test_float_dunder_dispatch_still_works():
    env = run("""
class Half:
    def __float__():
        return 0.5

result = float(Half())
""")
    assert env["result"] == 0.5


# ── list/tuple/set/frozenset ─────────────────────────────────────────────────

def test_container_constructors_zero_arg_forms():
    assert run_expr("list()") == []
    assert run_expr("tuple()") == ()
    assert run_expr("set()") == set()
    assert run_expr("frozenset()") == frozenset()


def test_container_constructors_convert_iterables():
    assert run_expr("list([1, 2])") == [1, 2]
    assert run_expr("tuple([1, 2])") == (1, 2)
    assert run_expr("set([1, 2, 2])") == {1, 2}
    assert run_expr("frozenset([1, 2])") == frozenset({1, 2})


def test_container_constructors_reject_explicit_null():
    # An explicitly passed null is not the same as an omitted argument:
    # CPython's list(None)/tuple(None)/set(None) raise TypeError.
    assert catches_type_error("list(null)")
    assert catches_type_error("tuple(null)")
    assert catches_type_error("set(null)")
    assert catches_type_error("frozenset(null)")


def test_container_constructors_reject_keywords():
    assert catches_type_error("list(x=[1, 2])")
    assert catches_type_error("tuple(x=[1, 2])")
    assert catches_type_error("set(x=[1, 2])")
    assert catches_type_error("frozenset(x=[1, 2])")


# ── reversed() ───────────────────────────────────────────────────────────────

def test_reversed_valid_forms_still_work():
    assert run_expr("list(reversed([1, 2, 3]))") == [3, 2, 1]
    env = run("""
class Seq:
    def __reversed__():
        return [9, 8]

result = reversed(Seq())
""")
    assert env["result"] == [9, 8]


def test_reversed_rejects_wrong_arity_and_keywords():
    assert catches_type_error("reversed()")
    assert catches_type_error("reversed([1, 2], [3])")
    assert catches_type_error("reversed(sequence=[1, 2])")


# ── sorted() ─────────────────────────────────────────────────────────────────

def test_sorted_valid_forms_still_work():
    assert run_expr("sorted([3, 1, 2])") == [1, 2, 3]
    assert run_expr("sorted([1, 2, 3], reverse=true)") == [3, 2, 1]
    assert run_expr("sorted([1, 3, 2], key=lambda x: -x)") == [3, 2, 1]
    assert run_expr("sorted(['pear', 'kiwi'], key=len)") == ['pear', 'kiwi']


def test_sorted_rejects_unknown_keywords_and_bad_arity():
    assert catches_type_error("sorted([2, 1], unknown=1)")
    assert catches_type_error("sorted()")
    assert catches_type_error("sorted(iterable=[2, 1])")
    # key/reverse are keyword-only in CPython.
    assert catches_type_error("sorted([2, 1], null, true)")
