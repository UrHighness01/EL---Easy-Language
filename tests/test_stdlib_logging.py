"""Tests for EL logging stdlib wrapper."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_basicConfig_runs():
    env = run("""
import logging
logging.basicConfig(level="WARNING")
""")
    # No error means success


def test_getLogger():
    env = run("""
import logging
logger = logging.getLogger("myapp")
""")
    assert env["logger"] is not None


def test_logger_methods(capsys):
    env = run("""
import logging
logging.basicConfig(level="DEBUG")
logging.info("info message")
logging.warning("warning message")
logging.error("error message")
""")
    # Should run without error


def test_constants():
    env = run("""
import logging
d = logging.DEBUG
i = logging.INFO
w = logging.WARNING
e = logging.ERROR
c = logging.CRITICAL
""")
    assert env["d"] < env["i"] < env["w"] < env["e"] < env["c"]


def test_named_logger_levels():
    env = run("""
import logging
logger = logging.getLogger("test_logger")
logging.logger_setLevel(logger, "ERROR")
logging.logger_error(logger, "this is an error")
""")
    # Should not raise


def test_logger_info():
    env = run("""
import logging
logger = logging.getLogger("test2")
logging.logger_info(logger, "hello from logger")
""")
    assert env["logger"] is not None
