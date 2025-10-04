from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, RuntimeErrorEL

def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_import_alias_and_attr():
    code = """
import sample_mod as sm
x = sm.VALUE
"""
    interp = run(code)
    assert interp.env.get('x') == 42

def test_from_import():
    code = """
from sample_mod import VALUE as V
x = V
"""
    interp = run(code)
    assert interp.env.get('x') == 42

def test_missing_symbol():
    code = """
from sample_mod import DOES_NOT_EXIST
"""
    try:
        run(code)
        assert False, 'Expected error'
    except Exception as e:
        assert 'not found' in str(e).lower()


def test_relative_import_outside_module_message():
    code = "from . import sub"
    try:
        run(code)
        assert False, 'Expected error'
    except RuntimeErrorEL as e:
        s = str(e)
        assert 'Relative import outside of module' in s and 'Add an __init__.el' in s


def test_relative_import_beyond_top_level_message():
    # Simulate executing inside a module by loading sample_mod then running a child with an invalid relative import
    interp = Interpreter()
    interp.load_module('sample_mod')
    code = "from ..pkg import name"
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp.current_file_name = interp.module_cache['sample_mod']['__file__']
    try:
        interp.exec(tree)
        assert False, 'Expected error'
    except RuntimeErrorEL as e:
        s = str(e)
        assert 'Relative import goes beyond top-level package' in s and 'level=' in s


def test_module_not_found_includes_search_paths(tmp_path):
    # Run with a custom path to make the message predictable
    interp = Interpreter()
    interp.module_search_path = [str(tmp_path)]
    try:
        interp.load_module('does_not_exist')
        assert False, 'Expected error'
    except RuntimeErrorEL as e:
        s = str(e)
        assert 'not found' in s and 'Searched:' in s


def test_missing_symbol_suggestion():
    code = "from sample_mod import VALU"  # close to VALUE
    try:
        run(code)
        assert False, 'Expected error'
    except RuntimeErrorEL as e:
        s = str(e)
        assert 'did you mean' in s or 'not found' in s
