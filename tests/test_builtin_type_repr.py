"""Regression test: printing a builtin-type global that's deliberately
kept as a bare Python function (list/set/tuple/frozenset/bytes/
bytearray - so it still works as a plain callable factory, e.g.
`collections.defaultdict(list)`) showed the raw function's default repr
(`<function install_builtins.<locals>.builtin_list at 0x...>`) instead
of looking like the type it represents (`<class 'list'>`), the way
Python's `print(list)` does and the way EL's `_BuiltinFunction`-wrapped
types (str/int/bool/dict) already did via their own __repr__.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter
import io
import contextlib


def run_and_capture(code: str) -> str:
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        interp.exec(program)
    return buf.getvalue()


def test_print_list_type():
    assert run_and_capture("print(list)") == "<class 'list'>\n"


def test_print_set_tuple_frozenset_bytes_bytearray():
    out = run_and_capture("""
print(set)
print(tuple)
print(frozenset)
print(bytes)
print(bytearray)
""")
    assert out == (
        "<class 'set'>\n"
        "<class 'tuple'>\n"
        "<class 'frozenset'>\n"
        "<class 'bytes'>\n"
        "<class 'bytearray'>\n"
    )


def test_str_builtin_on_list_type():
    out = run_and_capture("print(str(list))")
    assert out == "<class 'list'>\n"


def test_defaultdict_repr_shows_factory_as_class():
    out = run_and_capture("""
import collections
dd = collections.defaultdict(list)
dd["a"].append(1)
print(dd)
""")
    assert out == "defaultdict(<class 'list'>, {'a': [1]})\n"


def test_list_still_works_as_bare_callable_factory():
    # The whole point of keeping list/set/etc. as plain functions (not
    # interp-aware BuiltinFunction wrappers) is that real Python code can
    # still call them directly as zero-arg factories.
    out = run_and_capture("""
import collections
dd = collections.defaultdict(list)
dd["x"].append(1)
dd["x"].append(2)
print(dd["x"])
""")
    assert out == "[1, 2]\n"
