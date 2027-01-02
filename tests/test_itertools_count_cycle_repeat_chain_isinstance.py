"""
Regression: itertools.count/cycle/repeat/chain factories must be tagged with
_python_type so isinstance() works against the real itertools types, matching
CPython. Covered as an extension of the islice fix earlier this session.
"""
import os
import textwrap

import pytest

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_el(src: str):
    old = os.environ.get("EL_PURE_STDLIB")
    os.environ["EL_PURE_STDLIB"] = "0"
    try:
        interp = Interpreter()
        toks = Lexer(src).lex()
        program = Parser(toks).parse()
        interp.exec(program)
    finally:
        if old is None:
            os.environ.pop("EL_PURE_STDLIB", None)
        else:
            os.environ["EL_PURE_STDLIB"] = old


def test_count_isinstance():
    run_el(textwrap.dedent("""
    import itertools
    c = itertools.count(1)
    assert isinstance(c, itertools.count)
    """))


def test_cycle_isinstance():
    run_el(textwrap.dedent("""
    import itertools
    c = itertools.cycle([1, 2, 3])
    assert isinstance(c, itertools.cycle)
    """))


def test_repeat_isinstance():
    run_el(textwrap.dedent("""
    import itertools
    r = itertools.repeat("A", 3)
    assert isinstance(r, itertools.repeat)
    """))


def test_chain_isinstance():
    run_el(textwrap.dedent("""
    import itertools
    ch = itertools.chain([1, 2], [3, 4])
    assert isinstance(ch, itertools.chain)
    """))
