"""
Regression test: itertools.islice(...) is recognized by isinstance()
against itertools.islice, matching CPython. This exercises the FFI
stdlib itertools module (not the pure_stdlib overlay, which returns a
plain generator for islice by established design), so EL_PURE_STDLIB
is forced off for the duration of these tests.
"""
import os
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    old = os.environ.get('EL_PURE_STDLIB')
    os.environ['EL_PURE_STDLIB'] = '0'
    try:
        interp = Interpreter()
        toks = Lexer(src).lex()
        program = Parser(toks).parse()
        interp.exec(program)
    finally:
        if old is None:
            os.environ.pop('EL_PURE_STDLIB', None)
        else:
            os.environ['EL_PURE_STDLIB'] = old


def test_islice_isinstance_true():
    code = textwrap.dedent("""
    import itertools
    it = itertools.islice([1, 2, 3, 4, 5], 2)
    assert isinstance(it, itertools.islice) == true
    """)
    run(code)


def test_islice_isinstance_false_for_list():
    code = textwrap.dedent("""
    import itertools
    assert isinstance([1, 2, 3], itertools.islice) == false
    """)
    run(code)
