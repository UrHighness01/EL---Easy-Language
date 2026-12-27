"""Regression test: email module had no implementation at all (neither
pure nor FFI) - `import email` failed with "Module 'email' not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_mime_text_roundtrip(monkeypatch):
    env = run("""
from email.mime.text import MIMEText
import email

msg = MIMEText("hello world")
msg["Subject"] = "Test"
raw = msg.as_string()
parsed = email.message_from_string(raw)
r_subject = parsed["Subject"]
r_payload = parsed.get_payload()
""", monkeypatch)
    assert env["r_subject"] == "Test"
    assert env["r_payload"] == "hello world"


def test_mime_multipart_attach(monkeypatch):
    env = run("""
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

mp = MIMEMultipart()
mp.attach(MIMEText("part1"))
mp.attach(MIMEText("part2"))
r = len(mp.get_payload())
""", monkeypatch)
    assert env["r"] == 2


def test_parseaddr(monkeypatch):
    env = run("""
import email
name, addr = email.parseaddr("John Doe <john@example.com>")
""", monkeypatch)
    assert env["name"] == "John Doe"
    assert env["addr"] == "john@example.com"
