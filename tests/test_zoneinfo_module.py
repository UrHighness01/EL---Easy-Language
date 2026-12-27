"""Regression test: zoneinfo module had no implementation at all."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_zoneinfo_construction_and_key(monkeypatch):
    env = run("""
import zoneinfo
tz = zoneinfo.ZoneInfo("America/New_York")
r = tz.key
""", monkeypatch)
    assert env["r"] == "America/New_York"


def test_zoneinfo_used_as_tzinfo(monkeypatch):
    env = run("""
import zoneinfo
import datetime
tz = zoneinfo.ZoneInfo("UTC")
dt = datetime.datetime(2024, 1, 1, tzinfo=tz)
r = str(dt.tzinfo)
""", monkeypatch)
    assert env["r"] == "UTC"


def test_not_found_error_is_raised(monkeypatch):
    env = run("""
import zoneinfo
caught = false
try:
    zoneinfo.ZoneInfo("Not/AZone")
except zoneinfo.ZoneInfoNotFoundError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True


def test_available_timezones_nonempty(monkeypatch):
    env = run("""
import zoneinfo
zones = zoneinfo.available_timezones()
r = len(zones) > 0
""", monkeypatch)
    assert env["r"] is True
