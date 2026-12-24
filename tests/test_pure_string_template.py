"""Regression test: string.Template wasn't implemented in the pure EL
stdlib at all - `from string import Template` crashed with "Symbol
'Template' not found in module 'string'".
"""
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


def test_substitute_basic(monkeypatch):
    env = run("""
from string import Template
t = Template("$name is $age")
result = t.substitute(name="bob", age=30)
""", monkeypatch)
    assert env["result"] == "bob is 30"


def test_substitute_braced(monkeypatch):
    env = run("""
from string import Template
t = Template("${name}suffix")
result = t.substitute(name="pre")
""", monkeypatch)
    assert env["result"] == "presuffix"


def test_substitute_dollar_escape(monkeypatch):
    env = run("""
from string import Template
t = Template("$$100 for $name")
result = t.substitute(name="bob")
""", monkeypatch)
    assert env["result"] == "$100 for bob"


def test_substitute_missing_key_raises(monkeypatch):
    import pytest
    with pytest.raises(Exception):
        run("""
from string import Template
t = Template("$missing")
result = t.substitute()
""", monkeypatch)


def test_safe_substitute_leaves_missing_key(monkeypatch):
    env = run("""
from string import Template
t = Template("$name and $missing")
result = t.safe_substitute(name="bob")
""", monkeypatch)
    assert env["result"] == "bob and $missing"


def test_substitute_with_mapping_arg(monkeypatch):
    env = run("""
from string import Template
t = Template("$a-$b")
result = t.substitute({"a": "x", "b": "y"})
""", monkeypatch)
    assert env["result"] == "x-y"
