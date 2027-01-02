"""Pure json module: parse_float/parse_int hooks, allow_nan, indent forms,
bytes/bytearray input.

Previously:
- json.loads(parse_float=/parse_int=) raised "Unexpected keyword args".
- json.dumps(allow_nan=false) raised "Unexpected keyword args".
- json.dumps(indent="\t") failed (str indent unsupported); indent=0
  produced compact output instead of CPython's newline-separated form.
- json.loads(bytes/bytearray) failed instead of decoding.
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


def test_loads_parse_int_and_parse_float_hooks(monkeypatch):
    env = run("""
import json
a = json.loads("10", parse_int=lambda s: int(s) * 2)
b = json.loads("1.5", parse_float=lambda s: "F" + s)
c = json.loads('[1, 20, {"a": 3.5}]', parse_int=lambda s: int(s) + 1, parse_float=lambda s: float(s) * 2)
r = [a, b, c]
""", monkeypatch)
    assert env["r"] == [20, "F1.5", [2, 21, {"a": 7.0}]]


def test_dumps_allow_nan_false_raises(monkeypatch):
    env = run("""
import json
a = "none"
try:
    json.dumps(float("nan"), allow_nan=false)
except ValueError as e:
    a = str(e)
b = "none"
try:
    json.dumps([1, float("inf")], allow_nan=false)
except ValueError as e:
    b = str(e)
c = json.dumps(float("nan"))
r = [a, b, c]
""", monkeypatch)
    assert env["r"] == [
        "Out of range float values are not JSON compliant: nan",
        "Out of range float values are not JSON compliant: inf",
        "NaN",
    ]


def test_dumps_allow_nan_false_raises_default_stdlib(monkeypatch):
    # Same as test_dumps_allow_nan_false_raises above, but against the
    # default FFI-backed json module (EL_PURE_STDLIB unset) - its
    # dumps() wrapper in el/stdlib/json.py never accepted an allow_nan
    # parameter at all, so `json.dumps(x, allow_nan=false)` raised
    # "dumps() got an unexpected keyword argument 'allow_nan'" instead
    # of validating NaN/Infinity.
    monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
    interp = Interpreter()
    interp.exec(Parser(Lexer("""
import json
a = "none"
try:
    json.dumps(float("nan"), allow_nan=false)
except ValueError as e:
    a = str(e)
c = json.dumps(float("nan"))
r = [a, c]
""").lex()).parse())
    env = interp.env.values
    # CPython's exact wording varies by version: older versions (<=3.11)
    # say just "...not JSON compliant", newer ones append ": nan" -
    # assert the version-stable substring rather than the full message.
    assert env["r"][0].startswith("Out of range float values are not JSON compliant")
    assert env["r"][1] == "NaN"


def test_dumps_indent_str_and_zero(monkeypatch):
    env = run("""
import json
r = [json.dumps({"a": 1}, indent="\\t"), json.dumps([1, 2], indent=0),
     json.dumps([1, [2]], indent="  ")]
""", monkeypatch)
    assert env["r"] == [
        '{\n\t"a": 1\n}',
        "[\n1,\n2\n]",
        "[\n  1,\n  [\n    2\n  ]\n]",
    ]


def test_dumps_indent_nested_matches_cpython(monkeypatch):
    env = run("""
import json
r = json.dumps({"a": [1, {"b": 2}]}, indent=2)
""", monkeypatch)
    assert env["r"] == '{\n  "a": [\n    1,\n    {\n      "b": 2\n    }\n  ]\n}'


def test_loads_accepts_bytes_and_bytearray(monkeypatch):
    env = run("""
import json
r = [json.loads(b'{"a": 1}')["a"], json.loads(bytearray(b"[1, 2]")),
     json.loads(b"\\xef\\xbb\\xbf{\\"a\\": 1}")["a"]]
""", monkeypatch)
    assert env["r"] == [1, [1, 2], 1]


def test_loads_wrong_type_raises_type_error(monkeypatch):
    env = run("""
import json
try:
    json.loads(5)
except TypeError as e:
    r = str(e)
""", monkeypatch)
    assert env["r"] == "the JSON object must be str, bytes or bytearray, not int"
