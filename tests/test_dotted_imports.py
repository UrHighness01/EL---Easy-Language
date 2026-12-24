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


def test_import_submodule_without_alias_links_parent():
    # Regression test: `import os.path` (a real top-level module 'os.py'
    # with a same-named 'os/' subdirectory containing 'path.py') crashed
    # with KeyError('os') - the submodule resolved straight to a .py leaf
    # file, which returned before the parent-package-linking logic ever
    # ran, so self.module_cache['os'] was never populated for the
    # no-alias binding `self.env.assign('os', self.module_cache['os'])`.
    toks = Lexer("import os.path\nr = os.path.join('a', 'b')\n").lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    assert interp.env.get('r') == 'a/b'


def test_import_submodule_then_plain_parent_still_has_real_content():
    # Regression test: after `import os.path`, a later plain `import os`
    # used to return a stale empty namespace placeholder instead of the
    # real os module, since the parent-package step only ever created an
    # empty {'__name__': ...} dict without first checking whether a real
    # module existed at that path.
    toks = Lexer("import os.path\nimport os\nr = os.getcwd()\n").lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    assert interp.env.get('r') != ""
