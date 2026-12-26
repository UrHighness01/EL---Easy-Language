"""Regression test: os.walk()/os.scandir()/os.stat() were entirely
missing from el/stdlib/os.py's FFI wrapper - only the flattened
os.path-style helpers were exposed.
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


def test_walk_yields_root_dirs_files(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "f.txt").write_text("x")
    (tmp_path / "sub" / "g.txt").write_text("y")
    code = f"""
import os
entries = []
for root, dirs, files in os.walk({str(tmp_path)!r}):
    entries.append((root, sorted(dirs), sorted(files)))
"""
    interp = run_code(code)
    entries = interp.env.get('entries')
    assert entries[0] == (str(tmp_path), ['sub'], ['f.txt'])
    assert entries[1] == (str(tmp_path / "sub"), [], ['g.txt'])


def test_scandir_names_and_type_checks(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "f.txt").write_text("x")
    code = f"""
import os
names = []
for entry in os.scandir({str(tmp_path)!r}):
    names.append((entry.name, entry.is_dir(), entry.is_file()))
names.sort()
"""
    interp = run_code(code)
    assert interp.env.get('names') == [('f.txt', False, True), ('sub', True, False)]


def test_stat_size(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("hello")
    code = f"""
import os
st = os.stat({str(f)!r})
size = st.st_size
"""
    interp = run_code(code)
    assert interp.env.get('size') == 5
