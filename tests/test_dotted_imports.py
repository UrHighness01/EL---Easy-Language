from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter

def run_with_path(code: str, extra_path: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.module_search_path = ['.', extra_path]
    interp.exec(tree)
    return interp

def test_import_top_level_package(tmp_path):
    # Use pre-created tests/pkgs
    base = str((tmp_path / 'pkgs').resolve())
    # Copy from repo tests/pkgs into tmp to avoid side effects
    import shutil, os
    repo_pkgs = os.path.join(os.path.dirname(__file__), 'pkgs')
    shutil.copytree(repo_pkgs, base)
    code = """
import pkg
x = pkg['NAME']
y = pkg.mod['VALUE']
"""
    interp = run_with_path(code, base)
    assert interp.env.get('x') == 'pkg'
    assert interp.env.get('y') == 123

def test_import_dotted_as_alias(tmp_path):
    import shutil, os
    base = str((tmp_path / 'pkgs').resolve())
    repo_pkgs = os.path.join(os.path.dirname(__file__), 'pkgs')
    shutil.copytree(repo_pkgs, base)
    code = """
import pkg.sub.other as o
x = o['THING']
"""
    interp = run_with_path(code, base)
    assert interp.env.get('x') == 7

def test_from_import_symbol_and_submodule(tmp_path):
    import shutil, os
    base = str((tmp_path / 'pkgs').resolve())
    repo_pkgs = os.path.join(os.path.dirname(__file__), 'pkgs')
    shutil.copytree(repo_pkgs, base)
    code = """
from pkg import NAME as N, mod
x = N
y = mod['VALUE']
"""
    interp = run_with_path(code, base)
    assert interp.env.get('x') == 'pkg'
    assert interp.env.get('y') == 123

def test_relative_imports_in_package(tmp_path):
    import shutil, os
    base = str((tmp_path / 'pkgs').resolve())
    repo_pkgs = os.path.join(os.path.dirname(__file__), 'pkgs')
    shutil.copytree(repo_pkgs, base)
    code = f"""
import pkg.sub.use_rel as u
x = u['X']
"""
    interp = run_with_path(code, base)
    assert interp.env.get('x') == 130
