from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, RuntimeErrorEL

def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_basic_import():
    code = """
import sample_mod
x = sample_mod['VALUE']
"""
    interp = run(code)
    assert interp.env.get('x') == 42

def test_import_cached():
    code = """
import sample_mod
import sample_mod
# second import should not change value
x = sample_mod['VALUE']
"""
    interp = run(code)
    assert interp.env.get('x') == 42

def test_missing_module():
    code = """
import does_not_exist
"""
    try:
        run(code)
        assert False, 'Expected error'
    except RuntimeErrorEL as e:
        assert 'not found' in str(e)


def test_parenthesized_from_import_list():
    # Regression test: `from math import (sin, cos)` (parenthesized,
    # possibly multi-line import list) failed with "Expected symbol name".
    interp = run("""
from math import (sin, cos,
                  tan)
from os.path import (join,
                     exists)
r1 = round(sin(0))
r2 = join("a", "b")
""")
    assert interp.env.get('r1') == 0
    assert interp.env.get('r2') == "a/b"
