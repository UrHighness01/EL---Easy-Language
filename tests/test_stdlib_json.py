"""Tests for json stdlib module."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter, RuntimeErrorEL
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


def test_dumps_dict():
    env = run("""
import json
s = json.dumps({'a': 1, 'b': 2})
""")
    import json
    assert json.loads(env["s"]) == {"a": 1, "b": 2}


def test_loads_dict():
    env = run("""
import json
d = json.loads('{"x": 10, "y": 20}')
v = d['x']
""")
    assert env["v"] == 10


def test_dumps_list():
    env = run("""
import json
s = json.dumps([1, 2, 3])
""")
    assert env["s"] == "[1, 2, 3]"


def test_loads_list():
    env = run("""
import json
lst = json.loads('[10, 20, 30]')
first = lst[0]
""")
    assert env["first"] == 10


def test_dumps_null():
    env = run("""
import json
s = json.dumps(null)
""")
    assert env["s"] == "null"


def test_loads_null():
    env = run("""
import json
v = json.loads('null')
is_null = v == null
""")
    assert env["is_null"] is True


def test_dumps_bool():
    env = run("""
import json
t = json.dumps(true)
f = json.dumps(false)
""")
    assert env["t"] == "true"
    assert env["f"] == "false"


def test_dumps_nested():
    env = run("""
import json
obj = {'nums': [1, 2, 3], 'inner': {'key': 'val'}}
s = json.dumps(obj)
d = json.loads(s)
k = d['inner']['key']
""")
    assert env["k"] == "val"


def test_loads_invalid_raises():
    with pytest.raises(Exception):
        run("""
import json
json.loads('not json {{{')
""")


def test_dumps_string():
    env = run("""
import json
s = json.dumps('hello world')
""")
    assert env["s"] == '"hello world"'


def test_round_trip():
    env = run("""
import json
original = {'name': 'EL', 'version': 1, 'active': true, 'data': null}
serialized = json.dumps(original)
parsed = json.loads(serialized)
name = parsed['name']
ver = parsed['version']
""")
    assert env["name"] == "EL"
    assert env["ver"] == 1


def _run_ffi_backed(code, monkeypatch):
    # tests/conftest.py defaults EL_PURE_STDLIB=1 for the whole session, so
    # the plain run() helper above actually exercises el/pure_stdlib/json.el,
    # not the FFI-backed el/stdlib/json.py these regression tests target.
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    return run(code)


def test_dumps_sort_keys(monkeypatch):
    # Regression test: dumps() didn't accept sort_keys at all.
    env = _run_ffi_backed("""
import json
s = json.dumps({'b': 2, 'a': 1}, sort_keys=true)
""", monkeypatch)
    assert env["s"] == '{"a": 1, "b": 2}'


def test_dumps_separators(monkeypatch):
    env = _run_ffi_backed("""
import json
s = json.dumps([1, 2, 3], separators=(",", ":"))
""", monkeypatch)
    assert env["s"] == "[1,2,3]"


def test_dumps_default_callback_reaches_nested_elinstance(monkeypatch):
    """Regression test: dumps()'s generic FFI argument conversion
    flattened `obj` (and anything nested inside it) into a plain dict
    of fields before dumps() ever ran, so a custom `default` callback
    was never actually called on a nested ELInstance - it already
    looked like an ordinary, already-serializable dict to the encoder.
    """
    env = _run_ffi_backed("""
import json

class Money:
    def __init__(amount):
        self.amount = amount
    def to_json():
        return self.amount

def default_handler(obj):
    return obj.to_json()

s1 = json.dumps({"price": Money(100)}, default=default_handler)
s2 = json.dumps([Money(1), Money(2)], default=default_handler)
""", monkeypatch)
    assert env["s1"] == '{"price": 100}'
    assert env["s2"] == "[1, 2]"


def test_dump_to_file_also_preserves_elinstance_identity(monkeypatch):
    env = _run_ffi_backed("""
import json
import io

class Money:
    def __init__(amount):
        self.amount = amount
    def to_json():
        return self.amount

def default_handler(obj):
    return obj.to_json()

buf = io.StringIO()
json.dump({"price": Money(50)}, buf, default=default_handler)
s = buf.getvalue()
""", monkeypatch)
    assert env["s"] == '{"price": 50}'
