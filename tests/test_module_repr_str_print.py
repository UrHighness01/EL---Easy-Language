"""
Regression: printing/repr'ing/str'ing an imported module leaked its raw
internal namespace dict (including potentially sensitive values like
os.environ) instead of CPython's "<module 'name' from '/path'>" repr.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_print_module_shows_module_repr():
    interp = run(textwrap.dedent("""
    import os
    r = str(os)
    """))
    r = interp.env.get('r')
    assert r.startswith("<module 'os' from '")
    assert r.endswith("'>")
    assert "__name__" not in r
    assert "environ" not in r


def test_repr_module_shows_module_repr():
    interp = run(textwrap.dedent("""
    import os
    r = repr(os)
    """))
    r = interp.env.get('r')
    assert r.startswith("<module 'os' from '")
    assert r.endswith("'>")


def test_submodule_import_repr():
    interp = run(textwrap.dedent("""
    import os.path
    r = str(os.path)
    """))
    r = interp.env.get('r')
    assert r == "<module 'os.path' from '%s'>" % interp.module_cache['os.path']['__file__']
