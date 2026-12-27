"""Tests for pure EL YAML module (yaml.el) — loads."""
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


NL = 'chr(10)'


def test_loads_scalar_string(monkeypatch):
    env = run(f"""
import yaml
doc = "name: Alice"
data = yaml.loads(doc)
v = data["name"]
""", monkeypatch)
    assert env["v"] == "Alice"


def test_loads_integer(monkeypatch):
    env = run("""
import yaml
data = yaml.loads("age: 25")
v = data["age"]
""", monkeypatch)
    assert env["v"] == 25


def test_loads_boolean(monkeypatch):
    env = run("""
import yaml
data = yaml.loads("flag: true")
v = data["flag"]
""", monkeypatch)
    assert env["v"] is True


def test_loads_nested(monkeypatch):
    sep = chr(10)
    yaml_text = "person:" + sep + "  name: Bob" + sep + "  age: 30"
    env = run(f"""
import yaml
sep = chr(10)
doc = "person:" + sep + "  name: Bob" + sep + "  age: 30"
data = yaml.loads(doc)
person = data["person"]
pname = person["name"]
""", monkeypatch)
    assert env["pname"] == "Bob"


def test_dumps_empty_string_value(monkeypatch):
    env = run("""
import yaml
data = {}
data["a"] = ""
data["b"] = "normal"
dumped = yaml.dumps(data)
back = yaml.loads(dumped)
va = back["a"]
vb = back["b"]
""", monkeypatch)
    assert env["va"] == ""
    assert env["vb"] == "normal"


def test_loads_list(monkeypatch):
    env = run(f"""
import yaml
sep = chr(10)
doc = "items:" + sep + "  - one" + sep + "  - two" + sep + "  - three"
data = yaml.loads(doc)
items = data["items"]
count = len(items)
""", monkeypatch)
    assert env["count"] == 3
    assert env["items"][0] == "one"
