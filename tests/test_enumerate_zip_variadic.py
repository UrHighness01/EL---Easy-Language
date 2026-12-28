"""Tests for enumerate()'s start= parameter and zip()'s variadic iterables.

Previously enumerate() accepted only a single positional argument (no
start offset at all), and zip() accepted exactly two iterables, raising
"takes N positional arguments but M were given" for anything else --
neither matched Python's actual signatures.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_enumerate_default_start():
    interp = run('x = list(enumerate(["a", "b"]))\n')
    assert interp.env.get('x') == [(0, "a"), (1, "b")]


def test_enumerate_custom_start():
    interp = run('x = list(enumerate(["a", "b"], 1))\n')
    assert interp.env.get('x') == [(1, "a"), (2, "b")]


def test_enumerate_negative_start():
    interp = run('x = list(enumerate(["a"], -5))\n')
    assert interp.env.get('x') == [(-5, "a")]


def test_enumerate_rejects_non_integer_start():
    # start follows __index__, not int() coercion: floats and strings
    # must raise TypeError instead of being truncated/parsed.
    for bad in ("2.9", '"2"'):
        interp = run(f"""
caught = false
try:
    enumerate(["a"], {bad})
except TypeError:
    caught = true
""")
        assert interp.env.get('caught') is True


def test_enumerate_accepts_index_dunder_start():
    interp = run("""
class Idx:
    def __index__():
        return 3
x = list(enumerate(["a"], Idx()))
""")
    assert interp.env.get('x') == [(3, "a")]


def test_zip_two_iterables_unchanged():
    interp = run('x = list(zip([1, 2], [3, 4]))\n')
    assert interp.env.get('x') == [(1, 3), (2, 4)]


def test_zip_three_iterables():
    interp = run('x = list(zip([1, 2], [3, 4], [5, 6]))\n')
    assert interp.env.get('x') == [(1, 3, 5), (2, 4, 6)]


def test_zip_single_iterable():
    interp = run('x = list(zip([1, 2, 3]))\n')
    assert interp.env.get('x') == [(1,), (2,), (3,)]


def test_zip_no_arguments():
    interp = run('x = list(zip())\n')
    assert interp.env.get('x') == []


def test_zip_stops_at_shortest():
    interp = run('x = list(zip([1, 2, 3], [4, 5]))\n')
    assert interp.env.get('x') == [(1, 4), (2, 5)]


def test_zip_strict_true_raises_on_uneven_lengths():
    """zip(..., strict=true) raised "unexpected keyword argument
    'strict'" - the bare builtin_zip() function took no **kwargs at
    all, unlike real Python's zip(), which has supported strict=
    since 3.10."""
    interp = run("""
caught = false
try:
    list(zip([1, 2, 3], [4, 5], strict=true))
except ValueError:
    caught = true
""")
    assert interp.env.get('caught') is True


def test_zip_strict_true_succeeds_on_even_lengths():
    interp = run('x = list(zip([1, 2, 3], [4, 5, 6], strict=true))\n')
    assert interp.env.get('x') == [(1, 4), (2, 5), (3, 6)]
