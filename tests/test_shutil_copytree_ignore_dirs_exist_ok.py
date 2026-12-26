"""Regression test: shutil.copytree() didn't accept ignore=/
dirs_exist_ok= keyword arguments - el/stdlib/shutil.py's copytree()
only took (src, dst), so either raised TypeError instead of filtering
copied names or refusing to merge into an existing directory tree,
like real Python's copytree does.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_copytree_ignore_callback(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.txt").write_text("x")
    (src / "b.log").write_text("y")
    dst = tmp_path / "dst"
    code = f"""
import shutil

def ignore_logs(dirpath, names):
    return [n for n in names if n.endswith(".log")]

shutil.copytree({str(src)!r}, {str(dst)!r}, ignore=ignore_logs)
"""
    interp = run_code(code)
    assert (dst / "a.txt").exists()
    assert not (dst / "b.log").exists()


def test_copytree_dirs_exist_ok(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.txt").write_text("x")
    dst = tmp_path / "dst"
    dst.mkdir()
    code = f"""
import shutil
shutil.copytree({str(src)!r}, {str(dst)!r}, dirs_exist_ok=true)
ok = true
"""
    interp = run_code(code)
    assert interp.env.get('ok') is True
    assert (dst / "a.txt").exists()


def test_copytree_without_dirs_exist_ok_still_raises(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    dst = tmp_path / "dst"
    dst.mkdir()
    code = f"""
import shutil
caught = false
try:
    shutil.copytree({str(src)!r}, {str(dst)!r})
except FileExistsError:
    caught = true
"""
    interp = run_code(code)
    assert interp.env.get('caught') is True
