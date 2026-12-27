"""Tests for system and retry modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_system_username(monkeypatch):
    env = run("import system\nu = system.username()", monkeypatch)
    assert env["u"] is not None

def test_system_home(monkeypatch):
    env = run("import system\nh = system.home_dir()", monkeypatch)
    assert "/" in env["h"]

def test_system_temp_dir(monkeypatch):
    env = run("import system\nt = system.temp_dir()", monkeypatch)
    assert env["t"] is not None

def test_retry_success(monkeypatch):
    env = run("""import retry
calls = []
def succeed():
    append(calls, 1)
    return 42
v = retry.retry(succeed, 3, 0.001)
""", monkeypatch)
    assert env["v"] == 42

def test_retry_fails_then_retries(monkeypatch):
    env = run("""import retry
attempts = []
count = []
def sometimes_fail():
    cnt = len(attempts)
    append(attempts, 1)
    if cnt < 1:
        raise "fail"
    return "ok"
v = retry.retry(sometimes_fail, 3, 0.001)
""", monkeypatch)
    assert env["v"] == "ok"

def test_crontab_match_minute(monkeypatch):
    env = run("import crontab\nr = crontab.match_minute(\"0\", 0)", monkeypatch)
    assert env["r"] is True

def test_crontab_match_minute_fail(monkeypatch):
    env = run("import crontab\nr = crontab.match_minute(\"0\", 15)", monkeypatch)
    assert env["r"] is False

def test_crontab_match_hour_range(monkeypatch):
    env = run("import crontab\na = crontab.match_hour(\"9-17\", 10)\nb = crontab.match_hour(\"9-17\", 20)", monkeypatch)
    assert env["a"] is True
    assert env["b"] is False

def test_crontab_match_weekday_range(monkeypatch):
    env = run("import crontab\na = crontab.match_weekday(\"1-5\", 3)\nb = crontab.match_weekday(\"1-5\", 6)", monkeypatch)
    assert env["a"] is True
    assert env["b"] is False

def test_crontab_match_range_with_step(monkeypatch):
    env = run("import crontab\na = crontab.match_minute(\"5-30/5\", 10)\nb = crontab.match_minute(\"5-30/5\", 11)", monkeypatch)
    assert env["a"] is True
    assert env["b"] is False

def test_crontab_match_minute_star_step(monkeypatch):
    env = run("import crontab\na = crontab.match_minute(\"*/15\", 30)\nb = crontab.match_minute(\"*/15\", 31)", monkeypatch)
    assert env["a"] is True
    assert env["b"] is False
