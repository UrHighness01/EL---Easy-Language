"""Regression test: el/stdlib/logging.py only exposed a handful of
free functions (debug/info/basicConfig/...), not real logging's core
classes (Handler/StreamHandler/FileHandler/Formatter/Logger/...) -
getLogger() already returned a real Python logging.Logger, so
addHandler()/setFormatter() with a real Handler/Formatter is the
common, expected usage that previously had no way to construct one."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_stream_handler_and_formatter(monkeypatch, capsys):
    env = run("""
import logging
logger = logging.getLogger("test_stream_handler_and_formatter")
logger.setLevel(logging.DEBUG)
logger.propagate = false
h = logging.StreamHandler()
fmt = logging.Formatter("%(levelname)s:%(message)s")
h.setFormatter(fmt)
logger.addHandler(h)
logger.info("hello")
""", monkeypatch)
    captured = capsys.readouterr()
    assert "INFO:hello" in captured.err


def test_level_name_and_null_handler(monkeypatch):
    env = run("""
import logging
r1 = logging.getLevelName(logging.INFO)
h = logging.NullHandler()
r2 = isinstance(h, logging.Handler)
""", monkeypatch)
    assert env["r1"] == "INFO"
    assert env["r2"] is True


def test_file_handler(monkeypatch, tmp_path):
    import os
    logfile = str(tmp_path / "test.log")
    env = run(f"""
import logging
logger = logging.getLogger("test_file_handler")
logger.setLevel(logging.DEBUG)
logger.propagate = false
h = logging.FileHandler({logfile!r})
logger.addHandler(h)
logger.info("to file")
h.close()
""", monkeypatch)
    with open(logfile) as f:
        content = f.read()
    assert "to file" in content
