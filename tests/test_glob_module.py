"""Regression test: the glob module ("Module 'glob' not found") wasn't
implemented at all. Implemented in pure EL, reusing the same builtins
(list_dir/is_dir/os_sep) and fnmatch approach pathlib.el's own
Path.glob()/rglob() already use, but supporting full pathname patterns
(wildcards in any path segment) and "**" recursive segments, matching
real Python's glob.glob()/iglob()/escape().
"""
import os
import shutil

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_glob_patterns(tmp_path, capsys):
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.txt").write_text("")
    (tmp_path / "sub" / "b.txt").write_text("")
    (tmp_path / "c.log").write_text("")

    base = str(tmp_path)
    code = f"""
import glob
print(sorted(glob.glob({base!r} + "/*.txt")))
print(sorted(glob.glob({base!r} + "/**/*.txt", recursive=true)))
print(sorted(glob.glob({base!r} + "/*/*.txt")))
print(glob.escape("a*b?c"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        f"['{base}/a.txt']",
        f"['{base}/a.txt', '{base}/sub/b.txt']",
        f"['{base}/sub/b.txt']",
        "a[*]b[?]c",
    ]


def test_glob_escape_leaves_close_bracket_alone(capsys):
    # Real Python's glob.escape() only brackets "*", "?" and "[" - "]"
    # has no special meaning to fnmatch on its own (only inside a
    # "[...]" set), so it must pass through unescaped.
    code = """
import glob
print(glob.escape("a]b[c*d?e"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["a]b[[]c[*]d[?]e"]
