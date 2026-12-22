"""Tests for jsonpath module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_jsonpath_child(monkeypatch):
    env = run("""import jsonpath
data = {"name": "Alice", "age": 30}
r = jsonpath.query(data, "$.name")
v = r[0]
""", monkeypatch)
    assert env["v"] == "Alice"

def test_jsonpath_nested(monkeypatch):
    env = run("""import jsonpath
data = {"user": {"name": "Bob"}}
r = jsonpath.query(data, "$.user.name")
v = r[0]
""", monkeypatch)
    assert env["v"] == "Bob"

def test_jsonpath_index(monkeypatch):
    env = run("""import jsonpath
data = {"items": [10, 20, 30]}
r = jsonpath.query(data, "$.items[1]")
v = r[0]
""", monkeypatch)
    assert env["v"] == 20

def test_jsonpath_empty(monkeypatch):
    env = run("import jsonpath\nr = jsonpath.query({}, \"$.x\")", monkeypatch)
    assert env["r"] is not None

def test_jsonpath_dot_wildcard_on_dict(monkeypatch):
    # compile() never recognized "$.*" (dot form) as a wildcard token at
    # all - it collected "*" as a literal child name instead, so "$.*"
    # looked for a key literally named "*" and always returned null.
    # Only the bracket form "$[*]" worked. Also, even once tokenized
    # correctly, the wildcard query logic only handled lists, not
    # dicts - "$.*" on an object means "all of its values", same as on
    # a list.
    env = run("""import jsonpath
data = {"a": 1, "b": 2, "c": 3}
r = jsonpath.query(data, "$.*")
v = r[0]
""", monkeypatch)
    assert sorted(env["v"]) == [1, 2, 3]

def test_jsonpath_dot_wildcard_on_list(monkeypatch):
    env = run("""import jsonpath
data = {"items": [1, 2, 3]}
r = jsonpath.query(data, "$.items.*")
v = r[0]
""", monkeypatch)
    assert env["v"] == [1, 2, 3]

def test_jsonpath_bracket_wildcard_still_works(monkeypatch):
    env = run("""import jsonpath
data = {"items": [1, 2, 3]}
r = jsonpath.query(data, "$.items[*]")
v = r[0]
""", monkeypatch)
    assert env["v"] == [1, 2, 3]
