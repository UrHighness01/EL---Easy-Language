"""Regression test: shutil.rmtree() didn't accept ignore_errors/onerror
keyword arguments at all - el/stdlib/shutil.py's rmtree() only took a
bare path, so rmtree(path, ignore_errors=True) raised TypeError instead
of silently ignoring the missing directory, like real Python's rmtree.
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


def test_rmtree_ignore_errors_on_missing_dir():
    code = """
import shutil
shutil.rmtree("/tmp/el-test-rmtree-nonexistent-xyz", ignore_errors=true)
ok = true
"""
    interp = run_code(code)
    assert interp.env.get('ok') is True


def test_rmtree_without_ignore_errors_still_raises():
    code = """
import shutil
caught = false
try:
    shutil.rmtree("/tmp/el-test-rmtree-nonexistent-xyz")
except FileNotFoundError:
    caught = true
"""
    interp = run_code(code)
    assert interp.env.get('caught') is True


def test_rmtree_onerror_callback_invoked(tmp_path):
    import os
    d = tmp_path / "protected"
    d.mkdir()
    (d / "f.txt").write_text("x")
    os.chmod(d, 0o000)
    try:
        code = f"""
import shutil
calls = []
def handler(func, path, exc_info):
    calls.append(path)
shutil.rmtree({str(d)!r}, onerror=handler)
"""
        interp = run_code(code)
        assert len(interp.env.get('calls')) > 0
    finally:
        os.chmod(d, 0o755)


def test_shutil_missing_helpers_and_errors(tmp_path):
    """shutil.Error/SameFileError/SpecialFileError and copymode/
    copystat/ignore_patterns/get_archive_formats/make_archive/
    unpack_archive were missing from the EL shutil wrapper."""
    src = str(tmp_path / "a.txt")
    dst = str(tmp_path / "b.txt")
    code = f"""
import shutil
import os
open("{src}", "w").write("hi")
shutil.copy("{src}", "{dst}")
shutil.copymode("{src}", "{dst}")
shutil.copystat("{src}", "{dst}")
ig = shutil.ignore_patterns("*.pyc")
fmts = shutil.get_archive_formats()
ufmts = shutil.get_unpack_formats()
has_errs = hasattr(shutil, "Error") and hasattr(shutil, "SameFileError") and hasattr(shutil, "SpecialFileError")
arc = shutil.make_archive("{str(tmp_path / 'arch')}", "zip", root_dir="{str(tmp_path)}")
ext = "{str(tmp_path / 'ext')}"
os.mkdir(ext)
shutil.unpack_archive(arc, ext)
unpacked = open(os.path.join(ext, "a.txt")).read()
"""
    interp = run_code(code)
    env = interp.env.values
    assert env["has_errs"] is True
    assert callable(env["ig"])
    assert len(env["fmts"]) > 0
    assert len(env["ufmts"]) > 0
    assert env["arc"].endswith(".zip")
    assert env["unpacked"] == "hi"
