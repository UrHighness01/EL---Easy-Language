"""Regression test: json.decoder/json.encoder were unreachable dotted
submodules even though json.py itself worked - same "flat module
blocks submodule" pattern as http.cookies/html.parser/urllib.request."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_json_decoder_submodule(monkeypatch):
    env = run("""
import json.decoder
r = json.decoder.JSONDecodeError
""", monkeypatch)
    assert env["r"] is not None


def test_json_encoder_submodule(monkeypatch):
    env = run("""
import json.encoder
enc = json.encoder.JSONEncoder()
r = enc.encode({"a": 1})
""", monkeypatch)
    assert env["r"] == '{"a": 1}'


def test_json_decoder_catches_malformed_json(monkeypatch):
    env = run("""
import json.decoder
caught = false
try:
    d = json.decoder.JSONDecoder()
    d.decode("not json")
except json.decoder.JSONDecodeError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True
