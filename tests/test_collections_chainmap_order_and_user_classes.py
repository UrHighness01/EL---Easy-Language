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


def test_user_dict_fromkeys_and_or_operators(capsys):
    """Pure-EL UserDict was missing fromkeys() and the dict union operators
    __or__/__ior__/__ror__ (Python 3.9+), present on real Python's
    collections.UserDict."""
    code = """
from collections import UserDict
d = UserDict.fromkeys(["x", "y"], 0)
print(dict(d))

a = UserDict({"a": 1})
b = UserDict({"b": 2})
c = a | b
print(dict(c))

a |= {"c": 3}
print(dict(a))

e = {"z": 9} | a
print(dict(e))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "{'x': 0, 'y': 0}",
        "{'a': 1, 'b': 2}",
        "{'a': 1, 'c': 3}",
        "{'z': 9, 'a': 1, 'c': 3}",
    ]


def test_user_list_clear_and_mul_operators(capsys):
    """Pure-EL UserList was missing clear() and the list repeat/concat
    operators __mul__/__rmul__/__imul__/__iadd__, present on real Python's
    collections.UserList."""
    code = """
from collections import UserList
l = UserList([1, 2])
print(list(l * 2))
print(list(2 * l))

l2 = UserList([1, 2])
l2 *= 2
print(list(l2))

l3 = UserList([1, 2])
l3 += [3, 4]
print(list(l3))

l3.clear()
print(list(l3), len(l3))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "[1, 2, 1, 2]",
        "[1, 2, 1, 2]",
        "[1, 2, 1, 2]",
        "[1, 2, 3, 4]",
        "[] 0",
    ]


def test_user_string_str_method_surface(capsys):
    """Pure-EL UserString only implemented upper/lower/strip/split/replace/
    startswith/endswith - missing most of str's method surface (lstrip/
    rstrip, find/rfind/index/rindex, count, title/capitalize/center/ljust/
    rjust/zfill, partition/rpartition, join, splitlines, the is* predicates,
    translate/swapcase/expandtabs/format/encode)."""
    code = """
from collections import UserString
s = UserString("  Hello World  ")
print(repr(s.lstrip()))
print(repr(s.rstrip()))
print(s.strip().find("World"))
print(s.strip().rfind("o"))
print(s.strip().index("W"))
print(s.strip().rindex("o"))
print(s.strip().count("o"))
print(s.strip().title())
print(s.strip().capitalize())
print(s.strip().center(20, "*"))
print(s.strip().ljust(10, "."))
print(s.strip().rjust(10, "."))
print(UserString("42").zfill(5))
p = s.strip().partition(" ")
print(p[0], p[1], p[2])
rp = s.strip().rpartition(" ")
print(rp[0], rp[1], rp[2])
print(UserString("-").join(["a", "b", "c"]))
print(UserString("a\\nb\\nc").splitlines())
print(UserString("abc").isalpha(), UserString("123").isdigit())
print(UserString("ABC").isupper(), UserString("abc").islower())
print(UserString("Hello").swapcase())
print(UserString("a\\tb").expandtabs(4))
print(UserString("{}-{}").format(1, 2))
print(UserString("hi").encode())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "'Hello World  '",
        "'  Hello World'",
        "6",
        "7",
        "6",
        "7",
        "2",
        "Hello World",
        "Hello world",
        "****Hello World*****",
        "Hello World",
        "Hello World",
        "00042",
        "Hello   World",
        "Hello   World",
        "a-b-c",
        "['a', 'b', 'c']",
        "True True",
        "True True",
        "hELLO",
        "a   b",
        "1-2",
        "b'hi'",
    ]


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
