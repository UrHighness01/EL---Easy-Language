"""
Regression test: glob.glob(..., recursive=True) with a "**" segment must
skip hidden (dotfile/dotdir) entries during recursive directory traversal,
matching real Python's glob module - previously _double_star_entries in
el/pure_stdlib/glob.el walked into/yielded hidden entries unconditionally.
"""
import os
import shutil
import tempfile
import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_in_dir(code, cwd):
    old_cwd = os.getcwd()
    os.chdir(cwd)
    try:
        interp = Interpreter()
        toks = Lexer(code).lex()
        program = Parser(toks).parse()
        interp.exec(program)
        return interp
    finally:
        os.chdir(old_cwd)


def _make_tree(root):
    os.makedirs(os.path.join(root, "a", "b"))
    os.makedirs(os.path.join(root, ".hidden"))
    open(os.path.join(root, "x.txt"), "w").close()
    open(os.path.join(root, "a", "f1.txt"), "w").close()
    open(os.path.join(root, "a", "b", "f2.txt"), "w").close()
    open(os.path.join(root, ".hidden", "h.txt"), "w").close()
    open(os.path.join(root, "a", ".dotfile"), "w").close()


def test_double_star_skips_hidden_dirs():
    root = tempfile.mkdtemp()
    try:
        _make_tree(root)
        code = textwrap.dedent("""
        import glob
        result = sorted(glob.glob("**/*.txt", recursive=true))
        """)
        interp = run_in_dir(code, root)
        assert interp.env.get('result') == [
            os.path.join("a", "b", "f2.txt"),
            os.path.join("a", "f1.txt"),
            "x.txt",
        ]
    finally:
        shutil.rmtree(root)


def test_double_star_skips_hidden_files_in_subdir():
    root = tempfile.mkdtemp()
    try:
        _make_tree(root)
        code = textwrap.dedent("""
        import glob
        result = sorted(glob.glob("a/**", recursive=true))
        """)
        interp = run_in_dir(code, root)
        assert os.path.join("a", ".dotfile") not in interp.env.get('result')
    finally:
        shutil.rmtree(root)
