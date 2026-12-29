"""Pure base64 decoders raise ValueError (binascii.Error) on bad characters.

CPython's binascii/base64 decoders raise binascii.Error (a ValueError
subclass) for invalid alphabet characters. The pure EL decoders indexed
their character maps directly, so invalid input raised a bare KeyError
(e.g. base64.b64decode("!!!notbase64") -> KeyError: '!').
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


def test_b64decode_invalid_char_raises_value_error(monkeypatch):
    env = run("""
import base64
r = "none"
try:
    base64.b64decode("!!!notbase64")
except ValueError as e:
    r = "ValueError"
except KeyError:
    r = "KeyError"
""", monkeypatch)
    assert env["r"] == "ValueError"


def test_b32decode_invalid_char_raises_value_error(monkeypatch):
    env = run("""
import base64
r = "none"
try:
    base64.b32decode("01890")
except ValueError as e:
    r = "ValueError"
except KeyError:
    r = "KeyError"
""", monkeypatch)
    assert env["r"] == "ValueError"


def test_b16decode_invalid_char_raises_value_error(monkeypatch):
    env = run("""
import base64
r = "none"
try:
    base64.b16decode("zz")
except ValueError as e:
    r = "ValueError"
except KeyError:
    r = "KeyError"
""", monkeypatch)
    assert env["r"] == "ValueError"


def test_valid_base64_decoding_still_works(monkeypatch):
    env = run("""
import base64
r = [base64.b64decode("SGVsbG8="), base64.b16decode("48656c6c6f")]
""", monkeypatch)
    assert env["r"] == [[72, 101, 108, 108, 111], [72, 101, 108, 108, 111]]
