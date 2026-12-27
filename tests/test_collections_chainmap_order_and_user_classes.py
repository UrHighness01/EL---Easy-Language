"""Regression tests:
1. ChainMap.__iter__ (used by dict()/keys()/values()/items()/len())
   iterated self.maps in forward order, instead of real Python's own
   algorithm (iterate maps in *reverse*, dict.update()-ing a key-only
   dict each time), producing a different, wrong key order whenever the
   maps' key sets only partially overlapped.
2. collections.UserDict/UserList/UserString ("Symbol 'UserDict' not
   found in module 'collections'") weren't implemented at all, despite
   being a common way to get dict/list/str-like behavior with
   overridable methods (EL can't subclass the builtin dict/list/str
   types directly).
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_chainmap_iteration_order_matches_real_python(capsys):
    code = """
from collections import ChainMap
cm = ChainMap({"a": 1}, {"b": 2, "a": 99})
cm["c"] = 3
print(list(cm.keys()))
print(dict(cm))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["['b', 'a', 'c']", "{'b': 2, 'a': 1, 'c': 3}"]


def test_user_dict_list_string(capsys):
    code = """
from collections import UserDict, UserList, UserString

class MyDict(UserDict):
    def __setitem__(key, value):
        print("setting", key, value)
        super().__setitem__(key, value)

d = MyDict()
d["x"] = 1
print(d["x"])

l = UserList([1, 2, 3])
l.append(4)
print(l)

us = UserString("hello")
print(us.upper())
print(us + " world")
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "setting x 1",
        "1",
        "[1, 2, 3, 4]",
        "HELLO",
        "hello world",
    ]


def test_user_dict_clear_and_popitem(capsys):
    """Pure-EL UserDict only implemented get/keys/values/items/copy/
    update/pop/setdefault - missing clear() and popitem(), both present
    on real Python's collections.UserDict (via its MutableMapping mixin)."""
    code = """
from collections import UserDict
d = UserDict({"a": 1, "b": 2})
print(d.popitem())
print(dict(d))
d.clear()
print(dict(d), len(d))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["('b', 2)", "{'a': 1}", "{} 0"]


def test_user_classes_ffi_mode_and_item_assignment(monkeypatch, capsys):
    """The FFI collections wrapper (el/stdlib/collections.py) didn't
    expose UserDict/UserList/UserString at all, and item assignment on a
    raw Python object with __setitem__ (like a UserDict instance) was
    rejected by _assign_index's hard-coded type allowlist."""
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    code = """
import collections
d = collections.UserDict({"a": 1})
d["b"] = 2
l = collections.UserList([1, 2])
l.append(3)
s = collections.UserString("hi")
print(d["a"], d["b"], len(d))
print(list(l))
print(s.upper(), len(s))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["1 2 2", "[1, 2, 3]", "HI 2"]
