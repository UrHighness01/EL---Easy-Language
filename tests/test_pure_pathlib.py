"""Tests for pure EL pathlib module (pure_stdlib/pathlib.el)."""
from __future__ import annotations
import os
import tempfile
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ── Path construction ─────────────────────────────────────────────────────────

def test_path_basic(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp")
s = str(p)
""", monkeypatch)
    assert env["s"] == "/tmp"


def test_path_truediv(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp") / "sub" / "file.txt"
s = str(p)
""", monkeypatch)
    assert env["s"] == "/tmp/sub/file.txt" or env["s"] == "/tmp/sub/file.txt"


def test_path_name(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
nm = p.name
""", monkeypatch)
    assert env["nm"] == "file.txt"


def test_path_stem(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
st = p.stem
""", monkeypatch)
    assert env["st"] == "file"


def test_path_suffix(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
sf = p.suffix
""", monkeypatch)
    assert env["sf"] == ".txt"


def test_path_no_suffix(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/README")
sf = p.suffix
""", monkeypatch)
    assert env["sf"] == ""


def test_path_parent(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
par = str(p.parent)
""", monkeypatch)
    assert env["par"] == "/tmp/sub"


def test_path_parent_root(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp")
par = str(p.parent)
""", monkeypatch)
    assert env["par"] == "/"


def test_path_dot_suffix(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/archive.tar.gz")
sf = p.suffix
st = p.stem
""", monkeypatch)
    assert env["sf"] == ".gz"
    assert env["st"] == "archive.tar"


# ── parts ─────────────────────────────────────────────────────────────────────

def test_path_parts(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
parts = p.parts
count = len(parts)
first = parts[0]
last = parts[3]
""", monkeypatch)
    assert env["count"] == 4
    assert env["first"] == "/"
    assert env["last"] == "file.txt"


# ── with_suffix / with_name ───────────────────────────────────────────────────

def test_with_suffix(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
p2 = p.with_suffix(".md")
s = str(p2)
""", monkeypatch)
    assert env["s"] == "/tmp/sub/file.md"


def test_with_name(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
p2 = p.with_name("other.txt")
s = str(p2)
""", monkeypatch)
    assert env["s"] == "/tmp/sub/other.txt"


# ── relative path ─────────────────────────────────────────────────────────────

def test_relative_path_basic(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("relative/path/file.txt")
s = str(p)
nm = p.name
""", monkeypatch)
    assert env["s"] == "relative/path/file.txt"
    assert env["nm"] == "file.txt"


def test_relative_path_truediv(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path(".") / "src" / "main.el"
s = str(p)
""", monkeypatch)
    assert "src" in env["s"]
    assert "main.el" in env["s"]


# ── equality ──────────────────────────────────────────────────────────────────

def test_path_eq(monkeypatch):
    env = run("""
import pathlib
p1 = pathlib.Path("/tmp/foo")
p2 = pathlib.Path("/tmp/foo")
p3 = pathlib.Path("/tmp/bar")
eq = p1 == p2
neq = p1 == p3
""", monkeypatch)
    assert env["eq"] is True
    assert env["neq"] is False


# ── exists using open() ───────────────────────────────────────────────────────

def test_path_exists_tmp(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp")
ex = p.exists()
""", monkeypatch)
    assert env["ex"] is True


def test_path_not_exists(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/__el_nonexistent_987654__.txt")
ex = p.exists()
""", monkeypatch)
    assert env["ex"] is False


# ── read_text / write_text ────────────────────────────────────────────────────

def test_write_and_read_text(tmp_path, monkeypatch):
    fpath = tmp_path / "test_pathlib.txt"
    env = run(f"""
import pathlib
p = pathlib.Path("{fpath}")
p.write_text("hello from pathlib")
content = p.read_text()
""", monkeypatch)
    assert env["content"] == "hello from pathlib"


# ── joinpath ──────────────────────────────────────────────────────────────────

def test_joinpath(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp")
p2 = p.joinpath("a", "b", "c.txt")
s = str(p2)
""", monkeypatch)
    assert env["s"] == "/tmp/a/b/c.txt"


# ── is_absolute ───────────────────────────────────────────────────────────────

def test_is_absolute(monkeypatch):
    env = run("""
import pathlib
p1 = pathlib.Path("/tmp/foo")
p2 = pathlib.Path("relative/path")
abs1 = p1.is_absolute()
abs2 = p2.is_absolute()
""", monkeypatch)
    assert env["abs1"] is True
    assert env["abs2"] is False


# ── anchor ────────────────────────────────────────────────────────────────────

def test_anchor(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
a = p.anchor
""", monkeypatch)
    assert env["a"] == "/"


# ── as_posix ──────────────────────────────────────────────────────────────────

def test_as_posix(monkeypatch):
    # Regression test: as_posix() wasn't implemented at all ("Attribute
    # 'as_posix' not found"), despite being a plain Path method in real
    # Python (forward-slash form of the path, regardless of platform).
    env = run("""
import pathlib
p = pathlib.Path("a") / "b" / "c.txt"
s = p.as_posix()
""", monkeypatch)
    assert env["s"] == "a/b/c.txt"


# ── relative_to / is_relative_to / match ───────────────────────────────────────

def test_relative_to(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("a/b/c.txt")
r = str(p.relative_to("a"))
r_same = str(p.relative_to("a/b/c.txt"))
""", monkeypatch)
    assert env["r"] == "b/c.txt"
    assert env["r_same"] == "."


def test_relative_to_raises_value_error(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("a/b/c.txt")
try:
    p.relative_to("x")
    err_msg = null
except ValueError as e:
    err_msg = str(e)
""", monkeypatch)
    assert env["err_msg"] == "'a/b/c.txt' is not in the subpath of 'x'"


def test_is_relative_to(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("a/b/c.txt")
r1 = p.is_relative_to("a")
r2 = p.is_relative_to("x")
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] is False


def test_match_glob_patterns(monkeypatch):
    # Regression test: Path.match() wasn't implemented at all. "match"
    # was also a hard-reserved keyword token in EL's lexer (unlike real
    # Python's contextual/soft 'match' statement keyword), so `def
    # match(...):` inside a class unconditionally failed to parse -
    # fixed in the parser alongside adding this method.
    env = run("""
import pathlib
p = pathlib.Path("a/b/c.txt")
m1 = p.match("*.txt")
m2 = p.match("*.md")
m3 = p.match("a/*/c.txt")
m4 = p.match("b/c.txt")
""", monkeypatch)
    assert env["m1"] is True
    assert env["m2"] is False
    assert env["m3"] is True
    assert env["m4"] is True


def test_path_classmethods_cwd_home(monkeypatch):
    """The pure overlay modeled Path as a factory function, so the
    standard Python spellings Path.cwd()/Path.home() failed with
    "Left side of '.' must be a module, class, or instance" - only the
    module-level pathlib.cwd()/pathlib.home() worked."""
    env = run("""
from pathlib import Path
c = str(Path.cwd())
h = str(Path.home())
""", monkeypatch)
    assert env["c"] != ""
    assert env["h"] != ""


def test_home_uses_env_var_not_hardcoded(monkeypatch):
    """Regression test: pathlib.home() previously returned a hardcoded
    "/home/jmax" path regardless of the actual environment, so it was
    wrong for any other user/machine/CI. It should honor $HOME like
    real Python's Path.home() (os.path.expanduser("~"))."""
    monkeypatch.setenv("HOME", "/custom/home/dir")
    env = run("""
import pathlib
h = str(pathlib.home())
""", monkeypatch)
    assert env["h"] == "/custom/home/dir"


def test_path_accepts_multiple_parts(monkeypatch):
    """Path() only accepted exactly one positional argument, so the
    standard Path(d, "file.txt") (Python's multiple path-segment form)
    raised "Path() takes 1 positional argument(s) but 2 were given"."""
    env = run("""
from pathlib import Path
p = str(Path("a", "b", "c"))
empty = str(Path())
absolute_reset = str(Path("/a", "/b"))
""", monkeypatch)
    assert env["p"] == "a/b/c"
    assert env["empty"] == "."
    assert env["absolute_reset"] == "/b"


def test_missing_path_methods_exist_and_work(tmp_path, monkeypatch):
    """read_bytes/write_bytes/stat/lstat/expanduser/as_uri/is_symlink/
    is_mount/rename/replace/symlink_to/chmod/open were all missing from
    the pure overlay's _Path ("Attribute ... not found"), even though
    the FFI pathlib exposes them."""
    p = tmp_path / "f.bin"
    q = tmp_path / "g.bin"
    env = run(f"""
from pathlib import Path
p = Path("{p}")
p.write_bytes(b"hello")
data = p.read_bytes()
size = p.stat().st_size
lstat_size = p.lstat().st_size
sym = p.is_symlink()
mnt = p.is_mount()
uri = p.as_uri().startswith("file://")
q = Path("{q}")
p.rename(q)
renamed_q_exists = q.exists()
renamed_p_exists = p.exists()
q.replace(p)
replaced_p_exists = p.exists()
with p.open("rb") as fh:
    opened = fh.read()
""", monkeypatch)
    assert env["data"] == b"hello"
    assert env["size"] == 5 and env["lstat_size"] == 5
    assert env["sym"] is False
    assert env["mnt"] is False
    assert env["uri"] is True
    assert env["renamed_q_exists"] is True
    assert env["renamed_p_exists"] is False
    assert env["replaced_p_exists"] is True
    assert env["opened"] == b"hello"


def test_module_level_helper_functions(monkeypatch):
    """The FFI pathlib wrapper exposes module-level helpers
    (create_path/exists/get_parent/get_name/get_stem/get_suffix/
    joinpath/resolve/glob); the pure overlay had none of them."""
    env = run("""
import pathlib
p = pathlib.Path("/tmp/foo/bar.txt")
created = str(pathlib.create_path("a", "b"))
name = pathlib.get_name(str(p))
stem = pathlib.get_stem(str(p))
suffix = pathlib.get_suffix(str(p))
parent = str(pathlib.get_parent(str(p)))
joined = str(pathlib.joinpath("/tmp", "x"))
""", monkeypatch)
    assert env["created"] == "a/b"
    assert env["name"] == "bar.txt"
    assert env["stem"] == "bar"
    assert env["suffix"] == ".txt"
    assert env["parent"] == "/tmp/foo"
    assert env["joined"] == "/tmp/x"


def test_path_ordering_and_hash(monkeypatch):
    """Real pathlib.Path supports ordering comparisons and is hashable
    (usable in sets/sorted()); the pure overlay only had __eq__."""
    env = run("""
import pathlib
a = pathlib.Path("a.txt")
b = pathlib.Path("b.txt")
lt = a < b
gt = a > b
le = a <= pathlib.Path("a.txt")
ge = a >= pathlib.Path("a.txt")
not_gt = b > a
s = {a, pathlib.Path("a.txt"), b}
set_len = len(s)
ordered = sorted([b, a])
ordered_strs = [str(p) for p in ordered]
""", monkeypatch)
    assert env["lt"] is True
    assert env["gt"] is False
    assert env["le"] is True
    assert env["ge"] is True
    assert env["not_gt"] is True
    assert env["set_len"] == 2
    assert env["ordered_strs"] == ["a.txt", "b.txt"]


def test_parts_is_a_tuple_not_a_list(monkeypatch):
    # Real Python's PurePath.parts is a tuple - pathlib.el's parts
    # property returned _splitall()'s result directly, which is a list.
    env = run("""
import pathlib
p = pathlib.Path("/a/b/c.txt")
parts = p.parts
is_tuple = isinstance(parts, tuple)
is_list = isinstance(parts, list)
""", monkeypatch)
    assert env["parts"] == ("/", "a", "b", "c.txt")
    assert env["is_tuple"] is True
    assert env["is_list"] is False
