"""
Regression test: repr(functools.partial(...)) matches CPython's
"functools.partial(<func>, args, kwargs)" format instead of leaking
the generic PythonFunction wrapper's "<PythonFunction 'name'>" repr.
"""
import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_partial_repr_shows_functools_partial_format():
    interp = run(textwrap.dedent("""
    import functools
    def f(a, b):
        return a + b
    p = functools.partial(f, 1)
    r = repr(p)
    """))
    r = interp.env.get('r')
    assert r.startswith("functools.partial(<function f")
    assert r.endswith(", 1)")


def test_partial_repr_includes_keyword_args():
    interp = run(textwrap.dedent("""
    import functools
    def f(a, b):
        return a + b
    p = functools.partial(f, b=2)
    r = repr(p)
    """))
    r = interp.env.get('r')
    assert "b=2" in r
