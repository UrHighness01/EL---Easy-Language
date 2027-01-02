"""
Regression test: multiprocessing.current_process (an EL-exposed bare factory
function wrapping real Python's multiprocessing.current_process) must be
tagged with _python_type so isinstance() against it works, matching the
established pattern for array.array/itertools/functools.partial/hmac.new/
zlib.compressobj etc. fixed earlier this session.

Without the tag, isinstance(multiprocessing.current_process(),
multiprocessing.current_process) raised an uncatchable internal
RuntimeErrorEL ("isinstance() arg 2 must be a class or tuple of classes")
instead of returning True.
"""
import os
import textwrap
import pytest

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


@pytest.fixture(autouse=True)
def _force_ffi_stdlib():
    old = os.environ.get('EL_PURE_STDLIB')
    os.environ['EL_PURE_STDLIB'] = '0'
    try:
        yield
    finally:
        if old is None:
            os.environ.pop('EL_PURE_STDLIB', None)
        else:
            os.environ['EL_PURE_STDLIB'] = old


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_current_process_isinstance():
    interp = run(textwrap.dedent("""
    import multiprocessing
    p = multiprocessing.current_process()
    r = isinstance(p, multiprocessing.current_process)
    """))
    assert interp.env.get('r') is True


def test_non_process_isinstance_false():
    interp = run(textwrap.dedent("""
    import multiprocessing
    r = isinstance(5, multiprocessing.current_process)
    """))
    assert interp.env.get('r') is False


def test_parent_process_isinstance_when_none_is_false():
    # In the main process, parent_process() returns None - isinstance
    # against the tagged factory must not crash even then.
    interp = run(textwrap.dedent("""
    import multiprocessing
    p = multiprocessing.parent_process()
    r = isinstance(5, multiprocessing.parent_process)
    """))
    assert interp.env.get('p') is None
    assert interp.env.get('r') is False
