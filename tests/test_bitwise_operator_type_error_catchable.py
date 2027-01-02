"""Regression test: a mismatched-type bitwise operation (|, &, ^, <<, >>)
raised an untagged, uncatchable RuntimeErrorEL instead of a catchable
TypeError - `{"a": 1} | [1, 2]` (matching real Python's own "unsupported
operand type(s) for |: 'dict' and 'list'") escaped straight past
`except TypeError:` instead of being caught by it.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_dict_or_list_raises_catchable_type_error():
    env = run("""
try:
    r = {"a": 1} | [1, 2]
    r = "no error"
except TypeError:
    r = "TypeError"
""")
    assert env["r"] == "TypeError"


def test_and_xor_mismatched_types_raise_catchable_type_error():
    env = run("""
results = []
for expr_ok in [true, true]:
    pass
try:
    5 & "x"
    results.append("no error")
except TypeError:
    results.append("TypeError")
try:
    5 ^ "x"
    results.append("no error")
except TypeError:
    results.append("TypeError")
r = results
""")
    assert env["r"] == ["TypeError", "TypeError"]


def test_shift_mismatched_types_raise_catchable_type_error():
    env = run("""
results = []
try:
    5 << "x"
    results.append("no error")
except TypeError:
    results.append("TypeError")
try:
    5 >> "x"
    results.append("no error")
except TypeError:
    results.append("TypeError")
r = results
""")
    assert env["r"] == ["TypeError", "TypeError"]


def test_valid_bitwise_ops_still_work():
    env = run("""
r = [{"a": 1} | {"b": 2}, 5 & 3, 5 ^ 3, 5 << 1, 5 >> 1]
""")
    assert env["r"] == [{"a": 1, "b": 2}, 1, 6, 10, 2]
