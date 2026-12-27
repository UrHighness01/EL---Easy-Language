"""Tests for pure EL dotenv module (pure_stdlib/dotenv.el)."""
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


def test_parse_basic(monkeypatch):
    env = run("import dotenv\ne = dotenv.parse(\"KEY=value\")\nv = e[\"KEY\"]", monkeypatch)
    assert env["v"] == "value"


def test_parse_multiple(monkeypatch):
    env = run("""import dotenv
nl = chr(10)
e = dotenv.parse("A=1" + nl + "B=2")
va = e["A"]
vb = e["B"]
""", monkeypatch)
    assert env["va"] == "1"
    assert env["vb"] == "2"


def test_parse_quoted(monkeypatch):
    env = run("""import dotenv
e = dotenv.parse("KEY=\\"hello world\\"")
v = e["KEY"]
""", monkeypatch)
    assert env["v"] == "hello world"


def test_parse_comment(monkeypatch):
    env = run("""import dotenv
e = dotenv.parse("KEY=val # comment")
v = e["KEY"]
""", monkeypatch)
    assert env["v"] == "val"


def test_parse_blank_lines(monkeypatch):
    env = run("""import dotenv
nl = chr(10)
e = dotenv.parse("A=1" + nl + nl + nl + "B=2")
va = e["A"]
""", monkeypatch)
    assert env["va"] == "1"


def test_get(monkeypatch):
    env = run("""import dotenv
env = dotenv.parse("MYVAR=hello")
v = dotenv.get("MYVAR")
""", monkeypatch)
    assert env["v"] == "hello"


def test_get_default(monkeypatch):
    env = run("""import dotenv
v = dotenv.get("MISSING", "fallback")
""", monkeypatch)
    assert env["v"] == "fallback"


def test_set(monkeypatch):
    env = run("""import dotenv
dotenv.set("NEWKEY", "newval")
v = dotenv.get("NEWKEY")
""", monkeypatch)
    assert env["v"] == "newval"


def test_parse_empty(monkeypatch):
    env = run("import dotenv\ne = dotenv.parse(\"\")\nks = keys(e)\nc = len(ks)", monkeypatch)
    assert env["c"] == 0


def test_parse_single_quoted_hash_not_stripped(monkeypatch):
    # A "#" inside a single-quoted value is part of the value, not the
    # start of an inline comment (matches python-dotenv / double-quoted
    # handling). Regression: the comment-scanner only recognized double
    # quotes, so it wrongly truncated single-quoted values at the "#".
    env = run("""import dotenv
e = dotenv.parse("KEY='value#withhash'")
v = e["KEY"]
""", monkeypatch)
    assert env["v"] == "value#withhash"


def test_parse_double_quoted_hash_not_stripped(monkeypatch):
    env = run("""import dotenv
e = dotenv.parse("KEY=\\"value#withhash\\"")
v = e["KEY"]
""", monkeypatch)
    assert env["v"] == "value#withhash"


def test_parse_single_quoted_with_trailing_comment(monkeypatch):
    # A quoted value followed by a real trailing comment still has that
    # comment stripped - only the "#" inside the quotes is protected.
    env = run("""import dotenv
e = dotenv.parse("KEY='value#withhash' # trailing comment")
v = e["KEY"]
""", monkeypatch)
    assert env["v"] == "value#withhash"


def test_parse_double_quoted_with_trailing_comment(monkeypatch):
    env = run("""import dotenv
e = dotenv.parse("KEY=\\"value#withhash\\" # trailing comment")
v = e["KEY"]
""", monkeypatch)
    assert env["v"] == "value#withhash"
