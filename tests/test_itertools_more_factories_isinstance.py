"""
Regression tests: more itertools factory functions (product, permutations,
combinations, combinations_with_replacement, accumulate, pairwise, compress,
dropwhile, filterfalse, groupby, takewhile, zip_longest) must be tagged with
_python_type so isinstance() against the real itertools type works, matching
CPython. Same bug class as islice/count/cycle/repeat/chain fixed earlier.
"""
import os
import textwrap
import itertools as _py_itertools
import pytest

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


@pytest.fixture(autouse=True)
def _force_ffi_stdlib():
    old = os.environ.get("EL_PURE_STDLIB")
    os.environ["EL_PURE_STDLIB"] = "0"
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("EL_PURE_STDLIB", None)
        else:
            os.environ["EL_PURE_STDLIB"] = old


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)


def test_product_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.product([1, 2], [3, 4]), itertools.product)
    assert result == true
    """))


def test_permutations_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.permutations([1, 2, 3]), itertools.permutations)
    assert result == true
    """))


def test_combinations_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.combinations([1, 2, 3], 2), itertools.combinations)
    assert result == true
    """))


def test_combinations_with_replacement_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.combinations_with_replacement([1, 2], 2), itertools.combinations_with_replacement)
    assert result == true
    """))


def test_accumulate_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.accumulate([1, 2, 3]), itertools.accumulate)
    assert result == true
    """))


def test_compress_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.compress([1, 2, 3], [1, 0, 1]), itertools.compress)
    assert result == true
    """))


def test_dropwhile_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.dropwhile(lambda x: x < 2, [1, 2, 3]), itertools.dropwhile)
    assert result == true
    """))


def test_filterfalse_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.filterfalse(lambda x: x % 2, [1, 2, 3]), itertools.filterfalse)
    assert result == true
    """))


def test_groupby_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.groupby([1, 1, 2]), itertools.groupby)
    assert result == true
    """))


def test_takewhile_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.takewhile(lambda x: x < 2, [1, 2, 3]), itertools.takewhile)
    assert result == true
    """))


def test_zip_longest_isinstance():
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.zip_longest([1, 2], [3]), itertools.zip_longest)
    assert result == true
    """))


def test_pairwise_isinstance_if_available():
    if not hasattr(_py_itertools, "pairwise"):
        return
    run(textwrap.dedent("""
    import itertools
    result = isinstance(itertools.pairwise([1, 2, 3]), itertools.pairwise)
    assert result == true
    """))
