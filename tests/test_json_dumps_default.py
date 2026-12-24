"""Regression test: json.dumps(obj, default=fn) didn't support the
`default` keyword at all - serializing an otherwise-unserializable
object always raised TypeError instead of falling back to calling
`default(obj)` and serializing its result, as Python's json.dumps does.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_dumps_default_for_custom_object(monkeypatch):
    env = run("""
import json
class Custom:
    def __init__(v):
        self.v = v
def default(o):
    return {"v": o.v}
result = json.dumps(Custom(5), default=default)
""", monkeypatch)
    assert env["result"] == '{"v": 5}'


def test_dumps_default_nested_in_list(monkeypatch):
    env = run("""
import json
class Custom:
    def __init__(v):
        self.v = v
def default(o):
    return o.v
result = json.dumps([1, Custom(2), 3], default=default)
""", monkeypatch)
    assert env["result"] == "[1, 2, 3]"


def test_dumps_without_default_still_raises(monkeypatch):
    import pytest
    with pytest.raises(Exception):
        run("""
import json
class Custom:
    def __init__(v):
        self.v = v
result = json.dumps(Custom(5))
""", monkeypatch)
