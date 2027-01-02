import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)


def test_deque_isinstance():
    run(textwrap.dedent("""
    import collections
    d = collections.deque([1, 2, 3])
    assert isinstance(d, collections.deque)
    assert not isinstance([1, 2, 3], collections.deque)
    """))


def test_defaultdict_isinstance():
    run(textwrap.dedent("""
    import collections
    d = collections.defaultdict(int)
    assert isinstance(d, collections.defaultdict)
    assert not isinstance({}, collections.defaultdict)
    """))
