"""Tests for the pure EL calendar module (pure_stdlib/calendar.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_isleap(monkeypatch):
    env = run("""
import calendar
r1 = calendar.isleap(2024)
r2 = calendar.isleap(2023)
r3 = calendar.isleap(1900)
r4 = calendar.isleap(2000)
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] is False
    assert env["r3"] is False
    assert env["r4"] is True


def test_monthrange(monkeypatch):
    env = run("""
import calendar
r1 = calendar.monthrange(2024, 2)
r2 = calendar.monthrange(2023, 2)
r3 = calendar.monthrange(2024, 1)
""", monkeypatch)
    assert env["r1"] == (3, 29)
    assert env["r2"] == (2, 28)
    assert env["r3"] == (0, 31)


def test_weekday(monkeypatch):
    env = run("""
import calendar
r = calendar.weekday(2024, 1, 1)
""", monkeypatch)
    assert env["r"] == 0


def test_month_and_day_names(monkeypatch):
    env = run("""
import calendar
m = calendar.month_name[1]
d = calendar.day_name[0]
abbr = calendar.month_abbr[12]
""", monkeypatch)
    assert env["m"] == "January"
    assert env["d"] == "Monday"
    assert env["abbr"] == "Dec"


def test_leapdays(monkeypatch):
    env = run("""
import calendar
r = calendar.leapdays(2000, 2024)
""", monkeypatch)
    assert env["r"] == 6


def test_month_matches_real_python_format(monkeypatch):
    """Regression test: calendar.month()/monthcalendar()/TextCalendar/
    firstweekday()/setfirstweekday() were entirely missing from
    pure_stdlib/calendar.el.
    """
    import calendar as real_calendar
    env = run("""
import calendar
r = calendar.month(2024, 2)
""", monkeypatch)
    assert env["r"] == real_calendar.month(2024, 2)


def test_monthcalendar_matches_real_python(monkeypatch):
    import calendar as real_calendar
    env = run("""
import calendar
r = calendar.monthcalendar(2024, 2)
""", monkeypatch)
    assert env["r"] == [list(w) for w in real_calendar.monthcalendar(2024, 2)]


def test_textcalendar_formatmonth_matches_real_python(monkeypatch):
    import calendar as real_calendar
    env = run("""
import calendar
tc = calendar.TextCalendar()
r = tc.formatmonth(2024, 1)
""", monkeypatch)
    assert env["r"] == real_calendar.TextCalendar().formatmonth(2024, 1)


def test_firstweekday_default_and_setfirstweekday(monkeypatch):
    env = run("""
import calendar
before = calendar.firstweekday()
calendar.setfirstweekday(6)
after = calendar.firstweekday()
calendar.setfirstweekday(0)
""", monkeypatch)
    assert env["before"] == 0
    assert env["after"] == 6
