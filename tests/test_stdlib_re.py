"""Tests for stdlib/re.py - FFI wrapper over Python's re module."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ── match ─────────────────────────────────────────────────────────────────────

def test_match_found():
    env = run("""
import re
m = re.match("[0-9]+", "123abc")
""")
    assert env["m"] is not None


def test_match_not_found():
    env = run("""
import re
m = re.match("[0-9]+", "abc")
""")
    assert env["m"] is None


def test_match_group():
    env = run("""
import re
m = re.match("([a-z]+)@([a-z]+)", "alice@example")
g0 = m.group
g1 = m.group(0)
g2 = m.group(1)
g3 = m.group(2)
""")
    assert "alice" in str(env["g2"])
    assert "example" in str(env["g3"])


def test_match_span():
    env = run("""
import re
m = re.match("hello", "hello world")
s = m.span
start = m.start
end = m.end
""")
    assert env["s"] is not None


# ── search ─────────────────────────────────────────────────────────────────────

def test_search_found():
    env = run("""
import re
m = re.search("world", "hello world")
""")
    assert env["m"] is not None


def test_search_not_found():
    env = run("""
import re
m = re.search("xyz", "hello world")
""")
    assert env["m"] is None


def test_search_first_only():
    env = run("""
import re
m = re.search("[0-9]+", "abc123def456")
g = m.group(0)
""")
    assert env["g"] == "123"


# ── findall ───────────────────────────────────────────────────────────────────

def test_findall():
    env = run("""
import re
results = re.findall("[0-9]+", "abc123def456")
count = len(results)
first = results[0]
second = results[1]
""")
    assert env["count"] == 2
    assert env["first"] == "123"
    assert env["second"] == "456"


def test_findall_no_match():
    env = run("""
import re
results = re.findall("[0-9]+", "abcdef")
count = len(results)
""")
    assert env["count"] == 0


def test_findall_with_groups():
    env = run("""
import re
results = re.findall("([a-z]+)@([a-z]+)", "a@x b@y")
count = len(results)
""")
    assert env["count"] == 2


# ── sub ───────────────────────────────────────────────────────────────────────

def test_sub():
    env = run("""
import re
result = re.sub("[0-9]+", "X", "Room 101 and 202")
""")
    assert env["result"] == "Room X and X"


def test_sub_no_match():
    env = run("""
import re
result = re.sub("[0-9]+", "X", "Hello World")
""")
    assert env["result"] == "Hello World"


def test_sub_with_count():
    env = run("""
import re
result = re.sub("[0-9]+", "X", "1 2 3 4", 2)
""")
    assert env["result"] == "X X 3 4"


# ── subn ──────────────────────────────────────────────────────────────────────

def test_subn():
    env = run("""
import re
result = re.subn("[0-9]+", "X", "Room 101 and 202")
text = result[0]
count = result[1]
""")
    assert env["text"] == "Room X and X"
    assert env["count"] == 2


# ── split ─────────────────────────────────────────────────────────────────────

def test_split():
    env = run("""
import re
parts = re.split("[ \\t]+", "hello   world  test")
count = len(parts)
""")
    assert env["count"] == 3


def test_split_with_maxsplit():
    env = run("""
import re
parts = re.split("[ \\t]+", "a b c d", 2)
count = len(parts)
""")
    assert env["count"] == 3


# ── fullmatch ─────────────────────────────────────────────────────────────────

def test_fullmatch_success():
    env = run("""
import re
m = re.fullmatch("[0-9]+", "12345")
""")
    assert env["m"] is not None


def test_fullmatch_fail():
    env = run("""
import re
m = re.fullmatch("[0-9]+", "123abc")
""")
    assert env["m"] is None


# ── compile ───────────────────────────────────────────────────────────────────

def test_compile_search():
    env = run("""
import re
pat = re.compile("[0-9]+")
m = pat.search("abc123def")
g = m.group(0)
""")
    assert env["g"] == "123"


def test_compile_findall():
    env = run("""
import re
pat = re.compile("[a-z]+")
results = pat.findall("hello world")
count = len(results)
""")
    assert env["count"] == 2


def test_compile_match():
    env = run("""
import re
pat = re.compile("hello")
m = pat.match("hello world")
""")
    assert env["m"] is not None


def test_compile_sub():
    env = run("""
import re
pat = re.compile("[0-9]+")
result = pat.sub("NUM", "abc123def456")
""")
    assert env["result"] == "abcNUMdefNUM"


def test_compile_split():
    env = run("""
import re
pat = re.compile("[ \\t]+")
parts = pat.split("a b   c")
count = len(parts)
""")
    assert env["count"] == 3


# ── finditer ──────────────────────────────────────────────────────────────────

def test_finditer():
    env = run("""
import re
matches = re.finditer("[0-9]+", "a1 b22 c333")
count = 0
for m in matches:
    count = count + 1
""")
    assert env["count"] == 3


# ── escape ────────────────────────────────────────────────────────────────────

def test_escape():
    env = run("""
import re
result = re.escape("a.b+c")
""")
    r = env["result"]
    assert isinstance(r, str)
    assert len(r) > 3


# ── IGNORECASE flag ──────────────────────────────────────────────────────────

def test_ignorecase():
    env = run("""
import re
m1 = re.search("hello", "HELLO world")
m2 = re.search("hello", "HELLO world", re.IGNORECASE)
""")
    assert env["m1"] is None
    assert env["m2"] is not None


# ── Edge cases ────────────────────────────────────────────────────────────────

def test_empty_pattern():
    env = run("""
import re
m = re.match("", "abc")
g = m.group(0)
""")
    assert env["g"] == ""


def test_unicode():
    env = run("""
import re
m = re.search("é", "café")
""")
    assert env["m"] is not None


def test_special_chars_literal():
    env = run("""
import re
m = re.search("[.][+][*]", "test.+*abc")
""")
    assert env["m"] is not None


def test_sub_with_el_function_repl():
    # Regression test: re.sub(repl=EL function) passed the EL Function
    # straight to Python's re.sub, which calls it with the plain calling
    # convention - crashing with "Function.__call__() missing required
    # positional argument".
    env = run("""
import re
def repl(m):
    return m.group(0).upper()
s = re.sub("a+", repl, "baaanaa")
sn, n = re.subn("a+", repl, "baaanaa")
""")
    assert env["s"] == "bAAAnAA"
    assert env["sn"] == "bAAAnAA"
    assert env["n"] == 2


def test_compiled_pattern_sub_with_el_function_repl():
    """re.compile() returned the raw re.Pattern, whose own sub()/subn()
    bypassed _wrap_repl() - calling p.sub(el_function, s) crashed with
    "Function.__call__() missing 1 required positional argument:
    'args'" even though module-level re.sub() handled EL callbacks."""
    env = run("""
import re
p = re.compile(r"\\d+")
out = p.sub(lambda m: str(int(m.group()) * 2), "x123")
outn, n = p.subn(lambda m: "N", "a1 b2")
also_module = re.sub(p, "X", "a1")
""")
    assert env["out"] == "x246"
    assert env["outn"] == "aN bN"
    assert env["n"] == 2
    assert env["also_module"] == "aX"
