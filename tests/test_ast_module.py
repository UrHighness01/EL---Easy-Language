"""Regression test: ast module had no implementation at all (neither
pure nor FFI) - `import ast` failed with "Module 'ast' not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_ast_parse_and_dump(monkeypatch):
    env = run("""
import ast
tree = ast.parse("1 + 2")
r = ast.dump(tree)
""", monkeypatch)
    assert "BinOp" in env["r"]
    assert "Add" in env["r"]


def test_ast_literal_eval(monkeypatch):
    env = run("""
import ast
r = ast.literal_eval("[1, 2, 3]")
""", monkeypatch)
    assert env["r"] == [1, 2, 3]


def test_ast_walk(monkeypatch):
    env = run("""
import ast
tree = ast.parse("x = 1")
count = 0
for node in ast.walk(tree):
    count = count + 1
r = count
""", monkeypatch)
    assert env["r"] > 0
