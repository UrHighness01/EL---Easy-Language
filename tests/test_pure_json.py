"""Tests for pure EL JSON module (pure_json.el)."""
from __future__ import annotations
import json as _json
import pytest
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


# ── dumps ─────────────────────────────────────────────────────────────────────

def test_dumps_string(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps('hello', null)
""", monkeypatch)
    assert env["s"] == '"hello"'


def test_dumps_number(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(42, null)
""", monkeypatch)
    assert env["s"] == "42"


def test_dumps_float(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(3.14, null)
""", monkeypatch)
    assert "3.14" in env["s"]


def test_dumps_bool_true(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(true, null)
""", monkeypatch)
    assert env["s"] == "true"


def test_dumps_bool_false(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(false, null)
""", monkeypatch)
    assert env["s"] == "false"


def test_dumps_null(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(null, null)
""", monkeypatch)
    assert env["s"] == "null"


def test_dumps_list(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps([1, 2, 3], null)
""", monkeypatch)
    assert _json.loads(env["s"]) == [1, 2, 3]


def test_dumps_dict(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps({'a': 1}, null)
""", monkeypatch)
    assert _json.loads(env["s"]) == {"a": 1}


def test_dumps_list_of_dicts(monkeypatch):
    env = run("""
import pure_json
lst = [{'x': 1}, {'x': 2}]
s = pure_json.dumps(lst, null)
""", monkeypatch)
    parsed = _json.loads(env["s"])
    assert parsed[0]["x"] == 1
    assert parsed[1]["x"] == 2


# ── loads ─────────────────────────────────────────────────────────────────────

def test_loads_string(monkeypatch):
    env = run("""
import pure_json
v = pure_json.loads('"hello"')
""", monkeypatch)
    assert env["v"] == "hello"


def test_loads_number(monkeypatch):
    env = run("""
import pure_json
v = pure_json.loads('42')
""", monkeypatch)
    assert env["v"] == 42


def test_loads_bool(monkeypatch):
    env = run("""
import pure_json
t = pure_json.loads('true')
f = pure_json.loads('false')
""", monkeypatch)
    assert env["t"] is True
    assert env["f"] is False


def test_loads_null(monkeypatch):
    env = run("""
import pure_json
v = pure_json.loads('null')
is_null = v == null
""", monkeypatch)
    assert env["is_null"] is True


def test_loads_list(monkeypatch):
    env = run("""
import pure_json
lst = pure_json.loads('[1, 2, 3]')
first = lst[0]
sz = len(lst)
""", monkeypatch)
    assert env["first"] == 1
    assert env["sz"] == 3


def test_loads_dict(monkeypatch):
    env = run("""
import pure_json
d = pure_json.loads('{"key": "val", "num": 99}')
v = d['key']
n = d['num']
""", monkeypatch)
    assert env["v"] == "val"
    assert env["n"] == 99


def test_round_trip(monkeypatch):
    env = run("""
import pure_json
original = {'name': 'EL', 'version': 2, 'active': true}
serialized = pure_json.dumps(original, null)
parsed = pure_json.loads(serialized)
name = parsed['name']
ver = parsed['version']
""", monkeypatch)
    assert env["name"] == "EL"
    assert env["ver"] == 2


# ── edge cases: nesting, whitespace, numbers ───────────────────────────────────

def test_loads_negative_and_exponent(monkeypatch):
    env = run("""
import pure_json
a = pure_json.loads('-17')
b = pure_json.loads('1.5e2')
""", monkeypatch)
    assert env["a"] == -17
    assert env["b"] == 150.0


def test_loads_nested(monkeypatch):
    env = run("""
import pure_json
d = pure_json.loads('{"a": {"b": [1, 2, 3]}}')
inner = d['a']['b']
""", monkeypatch)
    assert env["inner"] == [1, 2, 3]


def test_loads_empty_collections(monkeypatch):
    env = run("""
import pure_json
a = pure_json.loads('[]')
b = pure_json.loads('{}')
""", monkeypatch)
    assert env["a"] == []
    assert env["b"] == {}


def test_loads_whitespace_tolerant(monkeypatch):
    env = run("""
import pure_json
d = pure_json.loads('  {  "a" : 1  }  ')
""", monkeypatch)
    assert env["d"] == {"a": 1}


def test_loads_string_escapes(monkeypatch):
    env = run("""
import pure_json
# JSON text "a\\nb\\tc" -> decoded to a<LF>b<TAB>c
v = pure_json.loads('"a\\\\nb\\\\tc"')
""", monkeypatch)
    assert env["v"] == "a\nb\tc"


# ── error handling ──────────────────────────────────────────────────────────────

def test_loads_invalid_raises(monkeypatch):
    with pytest.raises(Exception):
        run("import pure_json\nv = pure_json.loads('{not json}')", monkeypatch)


def test_loads_extra_data_raises(monkeypatch):
    with pytest.raises(Exception):
        run("import pure_json\nv = pure_json.loads('123 456')", monkeypatch)


def test_loads_unterminated_string_raises(monkeypatch):
    with pytest.raises(Exception):
        run('import pure_json\nv = pure_json.loads(\'"abc\')', monkeypatch)


# ── indent / dump / load aliases ────────────────────────────────────────────────

def test_dumps_with_indent(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps({'a': 1}, 2)
""", monkeypatch)
    assert env["s"] == '{\n  "a": 1\n}'


def test_dumps_sort_keys(monkeypatch):
    # json.dumps(..., sort_keys=True) raised "Unexpected keyword args:
    # sort_keys" (not implemented at all), both compact and indented.
    env = run("""
import json
compact = json.dumps({'b': 1, 'a': 2}, sort_keys=true)
indented = json.dumps({'b': 1, 'a': 2}, indent=2, sort_keys=true)
nested = json.dumps({'z': {'y': 1, 'x': 2}, 'a': 1}, sort_keys=true)
unsorted = json.dumps({'b': 1, 'a': 2})
""", monkeypatch)
    assert env["compact"] == '{"a": 2, "b": 1}'
    assert env["indented"] == '{\n  "a": 2,\n  "b": 1\n}'
    assert env["nested"] == '{"a": 1, "z": {"x": 2, "y": 1}}'
    assert env["unsorted"] == '{"b": 1, "a": 2}'


def test_dump_and_load_aliases(monkeypatch):
    env = run("""
import pure_json
encoded = pure_json.dump([1, 2], null)
decoded = pure_json.load(encoded)
""", monkeypatch)
    assert env["decoded"] == [1, 2]


def test_loads_object_hook(monkeypatch):
    # Regression test: json.loads(..., object_hook=...) raised
    # "Unexpected keyword args: object_hook" (not implemented at all).
    env = run("""
import json
simple = json.loads('{"a": 1}', object_hook=lambda d: {**d, "decoded": true})
calls = []
def hook(d):
    calls.append(dict(d))
    return d
json.loads('{"a": {"b": 1}, "c": 2}', object_hook=hook)
""", monkeypatch)
    assert env["simple"] == {"a": 1, "decoded": True}
    assert env["calls"] == [{"b": 1}, {"a": {"b": 1}, "c": 2}]


def test_json_decode_error_exposed(monkeypatch):
    """json.JSONDecodeError was missing from the pure json overlay; a
    dangling `except json.JSONDecodeError:` silently matched everything
    via the unknown-name catch-all instead of the real error class."""
    env = run("""
import json
has_attr = hasattr(json, "JSONDecodeError")
caught = false
try:
    json.loads("{bad")
except json.JSONDecodeError:
    caught = true
""", monkeypatch)
    assert env["has_attr"] is True
    assert env["caught"] is True
