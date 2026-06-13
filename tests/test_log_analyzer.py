"""Tests for log_analyzer.el example program."""
from __future__ import annotations
from pathlib import Path
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run_file(filepath: str, code: str, monkeypatch):
    """Load an EL file then run extra code in the same interpreter."""
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()

    source = Path(filepath).read_text(encoding="utf-8")
    lexer = Lexer(source)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp.exec(ast)

    lexer2 = Lexer(code)
    tokens2 = lexer2.lex()
    parser2 = Parser(tokens2)
    ast2 = parser2.parse()
    interp.exec(ast2)
    return interp.env.values


EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"
LOG_PATH = str(EXAMPLES_DIR / "log_analyzer.el")


# ── parse_log_line ────────────────────────────────────────────────────────────

def test_parse_error_line(monkeypatch):
    env = run_file(LOG_PATH, """
entry = parse_log_line("2026-06-13 10:30:45 ERROR Connection timeout")
level = entry["level"]
msg = entry["message"]
""", monkeypatch)
    assert env["level"] == "ERROR"
    assert "timeout" in env["msg"]


def test_parse_info_line(monkeypatch):
    env = run_file(LOG_PATH, """
entry = parse_log_line("2026-06-13 10:30:46 INFO Server started up")
level = entry["level"]
msg = entry["message"]
""", monkeypatch)
    assert env["level"] == "INFO"
    assert "Server" in env["msg"]


def test_parse_warning_line(monkeypatch):
    env = run_file(LOG_PATH, """
entry = parse_log_line("2026-06-13 10:30:47 WARNING Disk space low")
level = entry["level"]
""", monkeypatch)
    assert env["level"] == "WARNING"


def test_parse_debug_line(monkeypatch):
    env = run_file(LOG_PATH, """
entry = parse_log_line("2026-06-13 10:30:48 DEBUG Request id=42")
level = entry["level"]
""", monkeypatch)
    assert env["level"] == "DEBUG"


def test_parse_critical_line(monkeypatch):
    env = run_file(LOG_PATH, """
entry = parse_log_line("2026-06-13 10:30:49 CRITICAL Out of memory")
level = entry["level"]
""", monkeypatch)
    assert env["level"] == "CRITICAL"


def test_parse_fatal_line(monkeypatch):
    env = run_file(LOG_PATH, """
entry = parse_log_line("2026-06-13 10:30:50 FATAL Kernel panic")
level = entry["level"]
""", monkeypatch)
    assert env["level"] == "FATAL"


def test_parse_unknown_line(monkeypatch):
    env = run_file(LOG_PATH, """
entry = parse_log_line("some random text without level")
level = entry["level"]
""", monkeypatch)
    assert env["level"] == "UNKNOWN"


# ── filter_by_level ───────────────────────────────────────────────────────────

def test_filter_error(monkeypatch):
    env = run_file(LOG_PATH, """
entries = [{"level": "ERROR", "message": "err1"}, {"level": "INFO", "message": "inf1"}, {"level": "ERROR", "message": "err2"}]
result = filter_by_level(entries, "ERROR")
count = len(result)
""", monkeypatch)
    assert env["count"] == 2


def test_filter_empty_returns_all(monkeypatch):
    env = run_file(LOG_PATH, """
entries = [{"level": "INFO", "message": "test"}]
result = filter_by_level(entries, "")
count = len(result)
""", monkeypatch)
    assert env["count"] == 1


def test_filter_none_found(monkeypatch):
    env = run_file(LOG_PATH, """
entries = [{"level": "INFO", "message": "test"}]
result = filter_by_level(entries, "CRITICAL")
count = len(result)
""", monkeypatch)
    assert env["count"] == 0


# ── count_by_level ────────────────────────────────────────────────────────────

def test_count_levels(monkeypatch):
    env = run_file(LOG_PATH, """
entries = [{"level": "ERROR"}, {"level": "INFO"}, {"level": "ERROR"}, {"level": "INFO"}]
counts = count_by_level(entries)
err_count = counts["ERROR"]
info_count = counts["INFO"]
""", monkeypatch)
    assert env["err_count"] == 2
    assert env["info_count"] == 2


# ── find_top_messages ─────────────────────────────────────────────────────────

def test_top_messages(monkeypatch):
    env = run_file(LOG_PATH, """
entries = [{"message": "error a"}, {"message": "error b"}, {"message": "error a"}, {"message": "error a"}, {"message": "error b"}]
top = find_top_messages(entries, 2)
count = len(top)
first_msg = top[0]["message"]
first_count = top[0]["count"]
""", monkeypatch)
    assert env["count"] == 2
    assert "error" in env["first_msg"]
    assert env["first_count"] >= 2


# ── summary ───────────────────────────────────────────────────────────────────

def test_summary(monkeypatch):
    env = run_file(LOG_PATH, """
entries = [{"level": "ERROR", "message": "err"}, {"level": "INFO", "message": "inf"}, {"level": "ERROR", "message": "err2"}]
s = summary(entries)
has_total = "Total entries: 3" in s
has_error = "ERROR: 2" in s
""", monkeypatch)
    assert env["has_total"] is True
    assert env["has_error"] is True


# ── sort_by_count ─────────────────────────────────────────────────────────────

def test_sort_by_count(monkeypatch):
    env = run_file(LOG_PATH, """
items = [{"message": "a", "count": 1}, {"message": "b", "count": 5}, {"message": "c", "count": 3}]
sorted_items = sort_by_count(items)
first = sorted_items[0]["message"]
last = sorted_items[2]["message"]
""", monkeypatch)
    assert env["first"] == "b"
    assert env["last"] == "a"
