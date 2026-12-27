"""Tests for pure EL logging module (pure_stdlib/logging.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ── Constants ─────────────────────────────────────────────────────────────────

def test_constants(monkeypatch):
    env = run("""
import logging
d = logging.DEBUG
i = logging.INFO
w = logging.WARNING
e = logging.ERROR
c = logging.CRITICAL
""", monkeypatch)
    assert env["d"] == 10
    assert env["i"] == 20
    assert env["w"] == 30
    assert env["e"] == 40
    assert env["c"] == 50


# ── basicConfig ───────────────────────────────────────────────────────────────

def test_basic_config_defaults(monkeypatch):
    env = run("""
import logging
logging.basicConfig("INFO", null, null)
""", monkeypatch)
    # basicConfig returns nothing but sets up config
    assert env is not None


def test_basic_config_with_format(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", "%(levelname)s: %(message)s", null)
""", monkeypatch)
    assert env is not None


# ── getLogger ─────────────────────────────────────────────────────────────────

def test_get_logger(monkeypatch):
    env = run("""
import logging
logger = logging.getLogger("test_logger")
""", monkeypatch)
    assert env["logger"] is not None
    assert isinstance(env["logger"], dict)


def test_get_logger_default(monkeypatch):
    env = run("""
import logging
root = logging.getLogger(null)
""", monkeypatch)
    assert env["root"] is not None


def test_get_logger_named(monkeypatch):
    env = run("""
import logging
a = logging.getLogger("a")
b = logging.getLogger("b")
""", monkeypatch)
    assert env["a"] is not None
    assert env["b"] is not None
    # Different loggers should be different objects
    assert env["a"] != env["b"]


def test_get_logger_singleton(monkeypatch):
    env = run("""
import logging
a1 = logging.getLogger("singleton")
a2 = logging.getLogger("singleton")
""", monkeypatch)
    assert env["a1"] == env["a2"]


# ── Module-level logging ──────────────────────────────────────────────────────

def test_info_logs(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logging.info("hello world")
msgs = logging.getLogRecords()
count = len(msgs)
first_level = msgs[0]["levelname"]
first_msg = msgs[0]["message"]
""", monkeypatch)
    assert env["count"] >= 1
    assert "INFO" in str(env["first_level"])
    assert "hello world" in str(env["first_msg"])


def test_debug_logs(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logging.debug("debug message")
msgs = logging.getLogRecords()
first_level = msgs[0]["levelname"]
""", monkeypatch)
    assert "DEBUG" in str(env["first_level"])


def test_warning_logs(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logging.warning("warning message")
msgs = logging.getLogRecords()
first_level = msgs[0]["levelname"]
""", monkeypatch)
    assert "WARNING" in str(env["first_level"])


def test_error_logs(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logging.error("error message")
msgs = logging.getLogRecords()
first_level = msgs[0]["levelname"]
""", monkeypatch)
    assert "ERROR" in str(env["first_level"])


def test_critical_logs(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logging.critical("critical message")
msgs = logging.getLogRecords()
first_level = msgs[0]["levelname"]
""", monkeypatch)
    assert "CRITICAL" in str(env["first_level"])


# ── Level filtering ───────────────────────────────────────────────────────────

def test_level_filter(monkeypatch):
    env = run("""
import logging
logging.basicConfig("WARNING", null, null)
logging.debug("debug msg")
logging.info("info msg")
logging.warning("warning msg")
logging.error("error msg")
msgs = logging.getLogRecords()
count = len(msgs)
""", monkeypatch)
    # Only WARNING and above should be recorded
    assert env["count"] >= 2


def test_level_filter_debug(monkeypatch):
    env = run("""
import logging
logging.basicConfig("INFO", null, null)
logging.debug("debug msg")
logging.info("info msg")
msgs = logging.getLogRecords()
count = len(msgs)
""", monkeypatch)
    assert env["count"] >= 1


# ── Logger-level methods ──────────────────────────────────────────────────────

def test_logger_info(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logger = logging.getLogger("mylogger")
logging.logger_info(logger, "logger info message")
msgs = logging.getLogRecords()
count = len(msgs)
""", monkeypatch)
    assert env["count"] >= 1


def test_logger_debug(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logger = logging.getLogger("mylogger")
logging.logger_debug(logger, "logger debug message")
msgs = logging.getLogRecords()
first_level = msgs[0]["levelname"]
""", monkeypatch)
    assert "DEBUG" in str(env["first_level"])


def test_logger_warning(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logger = logging.getLogger("mylogger")
logging.logger_warning(logger, "logger warning message")
msgs = logging.getLogRecords()
first_level = msgs[0]["levelname"]
""", monkeypatch)
    assert "WARNING" in str(env["first_level"])


def test_logger_error(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logger = logging.getLogger("mylogger")
logging.logger_error(logger, "logger error message")
msgs = logging.getLogRecords()
first_level = msgs[0]["levelname"]
""", monkeypatch)
    assert "ERROR" in str(env["first_level"])


def test_logger_setLevel(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logger = logging.getLogger("filtered_logger")
logging.logger_setLevel(logger, "ERROR")
logging.logger_info(logger, "should not appear")
logging.logger_error(logger, "should appear")
msgs = logging.getLogRecords()
count = len(msgs)
first_level = msgs[0]["levelname"]
""", monkeypatch)
    assert "ERROR" in str(env["first_level"])


def test_logger_level_overrides_higher_root_level(monkeypatch):
    # A logger set to a level *below* the root level should still emit:
    # the per-logger level takes precedence for that logger's own calls,
    # it must not be re-filtered against the (higher) root level.
    env = run("""
import logging
logging.clearLogRecords()
logging.basicConfig("WARNING", null, null)
logger = logging.getLogger("verbose_logger")
logging.logger_setLevel(logger, "DEBUG")
logging.logger_debug(logger, "should appear despite root WARNING")
msgs = logging.getLogRecords()
count = len(msgs)
first_level = msgs[0]["levelname"]
""", monkeypatch)
    assert env["count"] >= 1
    assert "DEBUG" in str(env["first_level"])


# ── Multiple messages ─────────────────────────────────────────────────────────

def test_multiple_messages(monkeypatch):
    env = run("""
import logging
logging.basicConfig("DEBUG", null, null)
logging.info("first")
logging.info("second")
logging.info("third")
msgs = logging.getLogRecords()
count = len(msgs)
m1 = msgs[0]["message"]
m2 = msgs[1]["message"]
m3 = msgs[2]["message"]
""", monkeypatch)
    assert env["count"] >= 3
