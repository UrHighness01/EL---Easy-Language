"""Tests for pure EL tree module (tree.el) — BST operations."""
from __future__ import annotations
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


def test_bst_insert_search(monkeypatch):
    env = run("""
import tree
root = null
root = tree.bst_insert(root, 5)
root = tree.bst_insert(root, 3)
root = tree.bst_insert(root, 7)
root = tree.bst_insert(root, 1)
found5 = tree.bst_search(root, 5)
found3 = tree.bst_search(root, 3)
found99 = tree.bst_search(root, 99)
""", monkeypatch)
    assert env["found5"] is True
    assert env["found3"] is True
    assert env["found99"] is False


def test_bst_min_max(monkeypatch):
    env = run("""
import tree
root = null
root = tree.bst_insert(root, 5)
root = tree.bst_insert(root, 2)
root = tree.bst_insert(root, 8)
root = tree.bst_insert(root, 1)
root = tree.bst_insert(root, 9)
mn = tree.bst_min(root)
mx = tree.bst_max(root)
""", monkeypatch)
    assert env["mn"] == 1
    assert env["mx"] == 9


def test_bst_inorder(monkeypatch):
    env = run("""
import tree
root = null
root = tree.bst_insert(root, 5)
root = tree.bst_insert(root, 3)
root = tree.bst_insert(root, 7)
root = tree.bst_insert(root, 1)
root = tree.bst_insert(root, 4)
ordered = tree.bst_inorder(root)
""", monkeypatch)
    assert env["ordered"] == [1, 3, 4, 5, 7]


def test_bst_height(monkeypatch):
    env = run("""
import tree
root = null
root = tree.bst_insert(root, 5)
root = tree.bst_insert(root, 3)
root = tree.bst_insert(root, 7)
h = tree.bst_height(root)
""", monkeypatch)
    assert env["h"] == 2


def test_bst_preorder(monkeypatch):
    env = run("""
import tree
root = null
root = tree.bst_insert(root, 5)
root = tree.bst_insert(root, 3)
root = tree.bst_insert(root, 7)
result = tree.bst_preorder(root)
first = result[0]
""", monkeypatch)
    assert env["first"] == 5
