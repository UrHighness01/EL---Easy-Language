"""Tests for del statement: variable, index, attribute."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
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


# ── del variable ─────────────────────────────────────────────────────────────

def test_del_variable():
    """del x removes x from scope."""
    env = run("""
x = 42
del x
""")
    assert "x" not in env


def test_del_variable_then_undefined():
    """Accessing a deleted variable raises RuntimeErrorEL."""
    from el.interpreter import RuntimeErrorEL
    with pytest.raises(RuntimeErrorEL):
        run("""
x = 1
del x
y = x
""")


def test_del_variable_and_reassign():
    """Deleted variable can be re-assigned."""
    env = run("""
x = 10
del x
x = 20
""")
    assert env["x"] == 20


# ── del list index ────────────────────────────────────────────────────────────

def test_del_list_index():
    """del lst[i] removes element at index."""
    env = run("""
lst = [1, 2, 3, 4]
del lst[1]
""")
    assert env["lst"] == [1, 3, 4]


def test_del_list_first():
    env = run("""
lst = [10, 20, 30]
del lst[0]
""")
    assert env["lst"] == [20, 30]


def test_del_list_last():
    env = run("""
lst = [10, 20, 30]
del lst[2]
""")
    assert env["lst"] == [10, 20]


def test_del_list_negative_index():
    env = run("""
lst = [1, 2, 3]
del lst[-1]
""")
    assert env["lst"] == [1, 2]


# ── del dict key ──────────────────────────────────────────────────────────────

def test_del_dict_key():
    """del d[k] removes key from dict."""
    env = run("""
d = {'a': 1, 'b': 2, 'c': 3}
del d['b']
""")
    assert env["d"] == {"a": 1, "c": 3}


def test_del_dict_missing_key_raises():
    """del d[missing] raises KeyError."""
    env = run("""
d = {'x': 1}
caught = false
try:
    del d['y']
except KeyError:
    caught = true
""")
    assert env["caught"] is True


# ── del attribute ─────────────────────────────────────────────────────────────

def test_del_attribute():
    """del obj.attr removes instance attribute."""
    from el.interpreter import ELInstance
    env = run("""
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(3, 4)
del p.x
""")
    p = env["p"]
    assert isinstance(p, ELInstance)
    assert "x" not in (p.fields or {})


def test_del_attribute_other_remains():
    """Deleting one attribute doesn't affect others."""
    env = run("""
class Box:
    def __init__(a, b):
        self.a = a
        self.b = b

b = Box(1, 2)
del b.a
result = b.b
""")
    assert env["result"] == 2


def test_del_missing_dict_key_preserves_original_key_type_and_value():
    # Regression test: `del d[key]` on a missing key re-raised via
    # `KeyError(str(e))` - but str(e) on a KeyError already reprs its
    # arg (str(KeyError(5)) == "5"), so wrapping that string as the new
    # KeyError's own arg double-repr'd it (KeyError(5) became
    # KeyError('5')) instead of preserving the original int key.
    env = run("""
d = {1: 2}
caught_str = ""
caught_repr = ""
try:
    del d[5]
except KeyError as e:
    caught_str = str(e)
    caught_repr = repr(e)
""")
    assert env["caught_str"] == "5"
    assert env["caught_repr"] == "KeyError(5)"
