"""Tests for pure EL cmd module (pure_stdlib/cmd.el)."""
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


def test_red(monkeypatch):
    env = run("import cmd\nr = cmd.red(\"error\")", monkeypatch)
    assert chr(27) in env["r"]
    assert "error" in env["r"]
    assert "31m" in env["r"]


def test_green(monkeypatch):
    env = run("import cmd\nr = cmd.green(\"ok\")", monkeypatch)
    assert "32m" in env["r"]


def test_bold(monkeypatch):
    env = run("import cmd\nr = cmd.bold(\"title\")", monkeypatch)
    assert "1m" in env["r"]


def test_header(monkeypatch):
    env = run("""import cmd
r = cmd.header("Section")
""", monkeypatch)
    assert "Section" in env["r"]
    assert "=" in env["r"]


def test_table(monkeypatch):
    env = run("""import cmd
r = cmd.table(["Name", "Age"], [["Alice", "30"], ["Bob", "25"]])
""", monkeypatch)
    assert "Name" in env["r"]
    assert "Alice" in env["r"]
    assert "Bob" in env["r"]


def test_table_empty(monkeypatch):
    env = run("""import cmd
r = cmd.table(["H"], [])
""", monkeypatch)
    assert "H" in env["r"]


def test_progress_start(monkeypatch):
    env = run("import cmd\nr = cmd.progress(0, 100, 10)", monkeypatch)
    assert "0%" in env["r"]
    assert "[" in env["r"]


def test_progress_mid(monkeypatch):
    env = run("import cmd\nr = cmd.progress(50, 100, 10)", monkeypatch)
    assert "50%" in env["r"]


def test_progress_complete(monkeypatch):
    env = run("import cmd\nr = cmd.progress(100, 100, 10)", monkeypatch)
    assert "100%" in env["r"]


def test_spinner(monkeypatch):
    env = run("import cmd\ncmd.spinner(0, 10, \"loading\")", monkeypatch)
    assert True  # no error


def test_dim(monkeypatch):
    env = run("import cmd\nr = cmd.dim(\"note\")", monkeypatch)
    assert "2m" in env["r"]
