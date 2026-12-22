"""Tests for configparser, svg, retry, ciphers modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_configparser_parse(monkeypatch):
    env = run("""import configparser
nl = chr(10)
c = configparser.parse("[s]" + nl + "k=v")
v = c["s"]["k"]
""", monkeypatch)
    assert env["v"] == "v"

def test_configparser_get(monkeypatch):
    env = run("""import configparser
nl = chr(10)
c = configparser.parse("[x]" + nl + "a=1")
v = c["x"]["a"]
""", monkeypatch)
    assert env["v"] == 1

def test_configparser_set(monkeypatch):
    env = run("""import configparser
c = {}
configparser.set(c, "sec", "k", "val")
v = c["sec"]["k"]
""", monkeypatch)
    assert env["v"] == "val"

def test_configparser_sections(monkeypatch):
    env = run("""import configparser
nl = chr(10)
c = configparser.parse("[a]" + nl + "k=v" + nl + "[b]" + nl + "k=v")
s = configparser.sections(c)
cnt = len(s)
""", monkeypatch)
    assert env["cnt"] >= 2

def test_configparser_int(monkeypatch):
    env = run("""import configparser
nl = chr(10)
c = configparser.parse("[s]" + nl + "n=42")
v = c["s"]["n"]
""", monkeypatch)
    assert env["v"] == 42

def test_configparser_bool(monkeypatch):
    env = run("""import configparser
nl = chr(10)
c = configparser.parse("[s]" + nl + "f=true")
v = c["s"]["f"]
""", monkeypatch)
    assert env["v"] is True

    env = run("import svg\nr = svg.circle(50, 50, 30)", monkeypatch)
    assert "<circle" in env["r"]

    env = run("import svg\nr = svg.text(10, 20, \"hello\")", monkeypatch)
    assert "<text" in env["r"] and "hello" in env["r"]

    env = run("import ciphers\nr = ciphers.caesar_encrypt(\"abc\", 1)", monkeypatch)
    assert env["r"] == "bcd"

def test_ciphers_caesar_decrypt(monkeypatch):
    env = run("import ciphers\nr = ciphers.caesar_decrypt(\"bcd\", 1)", monkeypatch)
    assert env["r"] == "abc"

def test_ciphers_rot13(monkeypatch):
    env = run("import ciphers\nr = ciphers.rot13(\"test\")", monkeypatch)
    assert env["r"] == "grfg"

def test_ciphers_vigenere(monkeypatch):
    env = run("import ciphers\ne = ciphers.vigenere_encrypt(\"hello\", \"key\")\nd = ciphers.vigenere_decrypt(e, \"key\")\nm = d == \"hello\"", monkeypatch)
    assert env["m"] is True

def test_ciphers_vigenere_key_case_insensitive(monkeypatch):
    # The key's case must not affect the result (standard Vigenere
    # convention) - vigenere_encrypt/decrypt used to compute the shift
    # from the key's raw ord() without lowercasing it first, so an
    # uppercase key produced different (wrong) ciphertext than the same
    # key in lowercase.
    env = run("""import ciphers
e_lower = ciphers.vigenere_encrypt("Hello, World!", "key")
e_upper = ciphers.vigenere_encrypt("Hello, World!", "KEY")
same = e_lower == e_upper
d = ciphers.vigenere_decrypt(e_upper, "KEY")
""", monkeypatch)
    assert env["same"] is True
    assert env["d"] == "Hello, World!"

def test_retry_success(monkeypatch):
    env = run("""import retry
calls = []
def succeed():
    append(calls, 1)
    return 42
v = retry.retry(succeed, 3, 0.001)
c = len(calls)
""", monkeypatch)
    assert env["v"] == 42 and env["c"] == 1
