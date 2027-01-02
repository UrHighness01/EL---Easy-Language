"""Regression test: pure_stdlib collections.ChainMap was missing
clear/copy/pop/popitem/setdefault/update, present on real Python's
collections.ChainMap.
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


def test_chainmap_pop_removes_from_first_map_only(monkeypatch):
    env = run("""
import collections
first = {"a": 1}
second = {"a": 99, "b": 2}
cm = collections.ChainMap(first, second)
popped = cm.pop("a")
r_first = first
r_after = cm["a"]
""", monkeypatch)
    assert env["popped"] == 1
    assert env["r_first"] == {}
    assert env["r_after"] == 99


def test_chainmap_pop_missing_raises_key_error(monkeypatch):
    import pytest
    with pytest.raises(Exception):
        run("""
import collections
cm = collections.ChainMap({"a": 1}, {"b": 2})
cm.pop("b")
""", monkeypatch)


def test_chainmap_popitem_from_first_map(monkeypatch):
    env = run("""
import collections
first = {"only": 1}
cm = collections.ChainMap(first, {"other": 2})
item = cm.popitem()
r_first_empty = first
""", monkeypatch)
    assert env["item"] == ("only", 1)
    assert env["r_first_empty"] == {}


def test_chainmap_clear_only_clears_first_map(monkeypatch):
    env = run("""
import collections
first = {"a": 1}
second = {"b": 2}
cm = collections.ChainMap(first, second)
cm.clear()
r_first = first
r_second = second
""", monkeypatch)
    assert env["r_first"] == {}
    assert env["r_second"] == {"b": 2}


def test_chainmap_copy_is_independent_shallow_copy(monkeypatch):
    env = run("""
import collections
first = {"a": 1}
second = {"b": 2}
cm = collections.ChainMap(first, second)
cm2 = cm.copy()
cm2["a"] = 99
r_original_first = first
r_copy_a = cm2["a"]
""", monkeypatch)
    assert env["r_original_first"] == {"a": 1}
    assert env["r_copy_a"] == 99


def test_chainmap_setdefault_sets_in_first_map_when_absent(monkeypatch):
    env = run("""
import collections
first = {}
cm = collections.ChainMap(first, {"a": 1})
r1 = cm.setdefault("a", 100)
r2 = cm.setdefault("b", 2)
r_first = first
""", monkeypatch)
    assert env["r1"] == 1
    assert env["r2"] == 2
    assert env["r_first"] == {"b": 2}


def test_chainmap_update_writes_to_first_map(monkeypatch):
    env = run("""
import collections
first = {}
cm = collections.ChainMap(first, {"a": 1})
cm.update({"x": 10}, y=20)
r_first = first
""", monkeypatch)
    assert env["r_first"] == {"x": 10, "y": 20}


def test_chainmap_del_missing_from_first_map_message(monkeypatch):
    # Real Python's ChainMap.__delitem__ raises a KeyError with a
    # specific message ("Key not found in the first mapping: 'y'") when
    # the key exists in a later map but not the first - a plain
    # KeyError(key) (CPython's generic default) is the wrong message for
    # this case, even though both are KeyErrors.
    env = run("""
import collections
cm = collections.ChainMap({"x": 1}, {"y": 2})
caught = null
try:
    del cm["y"]
except KeyError as e:
    caught = str(e)
""", monkeypatch)
    assert env["caught"] == "\"Key not found in the first mapping: 'y'\""
