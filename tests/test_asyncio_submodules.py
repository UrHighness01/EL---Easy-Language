"""Regression test: asyncio.subprocess/asyncio.streams/asyncio.protocols
were unreachable as dotted submodules (even though asyncio itself and
asyncio.subprocess's underlying functionality already existed via the
flat asyncio.py module's gather/etc. wrappers)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_asyncio_subprocess_importable(monkeypatch):
    env = run("""
import asyncio.subprocess
r = asyncio.subprocess.PIPE
""", monkeypatch)
    assert env["r"] is not None


def test_asyncio_streams_importable(monkeypatch):
    env = run("""
import asyncio.streams
r = asyncio.streams.StreamReader
""", monkeypatch)
    assert env["r"] is not None


def test_asyncio_protocols_importable(monkeypatch):
    env = run("""
import asyncio.protocols
r = asyncio.protocols.Protocol
""", monkeypatch)
    assert env["r"] is not None
