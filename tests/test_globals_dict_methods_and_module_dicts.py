"""Regression tests: globals()/locals()/__globals__ must expose real dict
methods by attribute even when a key shares the name.

EL installs its helper builtins (get/keys/values/items/...) into the same
scope mapping globals() returns, and attribute access on dicts previously
resolved the matching *key* before the dict method. So `globals().get("x")`
resolved `get` to the builtin dict_get helper (raising "missing required
positional argument 'key'") instead of dict.get, and `globals().keys()`
hit the builtin `keys(d)` helper.

Scope dicts (interpreter._ScopeDict) now expose callable dict attributes
before key lookup, while plain EL dicts keep the established key-first
behavior (see test_dict_dot_methods.py) and module namespaces keep
resolving their exported names (e.g. a module-level `get()` function).
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch=None, pure=False):
    if monkeypatch is not None:
        monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_globals_get_resolves_dict_method(monkeypatch):
    env = run("""
x = 1
g = globals()
r = [g.get("x"), g.get("missing", 9), globals().get("x")]
""", monkeypatch)
    assert env["r"] == [1, 9, 1]


def test_globals_get_with_user_global_named_get(monkeypatch):
    env = run("""
get = 42
r = globals().get("get")
""", monkeypatch)
    assert env["r"] == 42


def test_globals_keys_values_items_are_dict_methods(monkeypatch):
    env = run("""
x = 1
r = [
    "x" in globals().keys(),
    1 in globals().values(),
    ("x", 1) in globals().items(),
]
""", monkeypatch)
    assert env["r"] == [True, True, True]


def test_locals_and_function_globals_dict_methods(monkeypatch):
    env = run("""
x = 1
def f():
    y = 2
    return [locals().get("y"), f.__globals__.get("x"), globals().get("x")]
r = f()
""", monkeypatch)
    assert env["r"] == [2, 1, 1]


def test_module_export_named_get_still_resolves(monkeypatch):
    env = run("""
import bits
import copy
import registry
reg = registry.create()
registry.set(reg, "a", 1)
r = [bits.get(5, 0), copy.copy([1, 2]), registry.get(reg, "a"), registry.keys(reg)]
""", monkeypatch, pure=True)
    assert env["r"] == [1, [1, 2], 1, ["a"]]
