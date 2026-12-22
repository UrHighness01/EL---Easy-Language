"""Tests for pure EL compat module (pure_stdlib/compat.el).

compat.el previously failed to even parse: a multi-line dict literal
(features = {...} spanning two lines) tripped "Unexpected token NEWLINE",
because EL's lexer had no Python-style implicit line continuation inside
unclosed brackets at all -- confirmed by testing plain multi-line calls/
literals directly against the lexer+parser, and that several files under
examples/ rely on the same pattern. Fixed in el/lexer.py by tracking
bracket depth and suppressing NEWLINE/INDENT/DEDENT while depth > 0.

Separately, to_int()/to_float() used `try: ... except e: return default`
to guard against bad input, but bare `except` in EL only catches
UserExceptionEL (explicit raise), not the RuntimeErrorEL that int()/
float() actually raise on invalid input -- so the fallback-to-default
behavior was completely dead code. Rewrote both with proactive text
validation instead of reactive exception catching.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_module_parses_and_imports(monkeypatch):
    # The module failing to even parse was the original bug -- this alone
    # would have failed before the lexer fix.
    env = run("import compat\nv = compat.el_version()", monkeypatch)
    assert env["v"] == "0.2.0.dev0"


def test_has_feature_known_and_unknown(monkeypatch):
    env = run("""import compat
a = compat.has_feature("fstrings")
b = compat.has_feature("bitwise")
c = compat.has_feature("totally_made_up")
""", monkeypatch)
    assert env["a"] is True
    assert env["b"] is True
    assert env["c"] is False


def test_is_py3(monkeypatch):
    env = run("import compat\nr = compat.is_py3()", monkeypatch)
    assert env["r"] is True


def test_ensure_list(monkeypatch):
    env = run("""import compat
already = compat.ensure_list([1, 2, 3])
wrapped = compat.ensure_list(5)
""", monkeypatch)
    assert env["already"] == [1, 2, 3]
    assert env["wrapped"] == [5]


def test_ensure_dict(monkeypatch):
    env = run("""import compat
already = compat.ensure_dict({"a": 1})
replaced = compat.ensure_dict(5)
""", monkeypatch)
    assert env["already"] == {"a": 1}
    assert env["replaced"] == {}


def test_to_int_valid_and_invalid(monkeypatch):
    env = run("""import compat
from_str = compat.to_int("42")
from_int = compat.to_int(7)
from_float = compat.to_int(3.9)
invalid = compat.to_int("not a number", -1)
default_used = compat.to_int("", -5)
whitespace = compat.to_int("  -17  ")
""", monkeypatch)
    assert env["from_str"] == 42
    assert env["from_int"] == 7
    assert env["from_float"] == 3
    assert env["invalid"] == -1
    assert env["default_used"] == -5
    assert env["whitespace"] == -17


def test_to_int_default_default_is_zero(monkeypatch):
    env = run('import compat\nr = compat.to_int("bad")', monkeypatch)
    assert env["r"] == 0


def test_to_float_valid_and_invalid(monkeypatch):
    env = run("""import compat
from_str = compat.to_float("3.14")
from_int_str = compat.to_float("42")
from_int = compat.to_float(5)
invalid = compat.to_float("nope", -1.0)
malformed = compat.to_float("1.2.3", -2.0)
""", monkeypatch)
    assert env["from_str"] == 3.14
    assert env["from_int_str"] == 42.0
    assert env["from_int"] == 5.0
    assert env["invalid"] == -1.0
    assert env["malformed"] == -2.0


def test_to_str(monkeypatch):
    env = run("""import compat
a = compat.to_str(42)
b = compat.to_str(true)
""", monkeypatch)
    assert env["a"] == "42"
    assert env["b"] == "True"


def test_to_bool(monkeypatch):
    env = run("""import compat
a = compat.to_bool(1)
b = compat.to_bool(0)
c = compat.to_bool("")
d = compat.to_bool("x")
""", monkeypatch)
    assert env["a"] is True
    assert env["b"] is False
    assert env["c"] is False
    assert env["d"] is True
