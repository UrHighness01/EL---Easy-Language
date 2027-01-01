"""Regression tests: module namespace introspection and export hygiene.

- Imported modules previously exported every non-underscore name in the
  module's global mapping, which includes EL's merged builtin helpers
  (get/keys/values/items/list/...), so `dir(math)` was polluted with
  builtin names and `math.get` resolved the builtin dict_get helper.
  Builtin defaults (unchanged from interpreter setup) are now excluded
  from exports; a module shadowing a builtin name still exports its own.
- `dir(module)` now lists the module namespace keys.
- `vars(module)` returns the live module namespace dict (not an empty
  instance __dict__ copy from the dict subclass).
- `module.__dict__` returns the module namespace itself.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_dir_module_lists_exports_not_builtins(monkeypatch):
    env = run("""
import math
r = [
    "pi" in dir(math),
    "get" in dir(math),
    "keys" in dir(math),
    "list" in dir(math),
    sorted(dir(math)) == dir(math),
]
""", monkeypatch)
    assert env["r"] == [True, False, False, False, True]


def test_vars_module_is_live_namespace_without_builtins(monkeypatch):
    env = run("""
import math
r = [
    vars(math) is math,
    "pi" in vars(math),
    "get" in vars(math),
    vars(math).get("pi") == math.pi,
    vars(math)["pi"] == math.pi,
]
""", monkeypatch)
    assert env["r"] == [True, True, False, True, True]


def test_module_dunder_dict_is_namespace(monkeypatch):
    env = run("""
import math
r = [math.__dict__ is math, isinstance(math.__dict__, dict), math.__dict__.get("pi") > 3]
""", monkeypatch)
    assert env["r"] == [True, True, True]


def test_module_shadowing_builtin_exports_own_definition(monkeypatch):
    env = run("""
import operator
import bits
r = [operator.abs(-5), bits.get(5, 0), bits.set(0, 0), "abs" in dir(operator)]
""", monkeypatch)
    assert env["r"] == [5, 1, 1, True]


def test_module_own_get_function_still_resolves(monkeypatch):
    env = run("""
import bits
import registry
reg = registry.create()
registry.set(reg, "a", 1)
r = [bits.get(5, 0), registry.get(reg, "a"), registry.keys(reg), "get" in dir(registry)]
""", monkeypatch)
    assert env["r"] == [1, 1, ["a"], True]
