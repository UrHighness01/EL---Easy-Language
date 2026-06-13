"""Tests for pure EL datetime module (datetime.el)."""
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


def test_is_leap_year(monkeypatch):
    env = run("""
import datetime
a = datetime.is_leap_year(2000)
b = datetime.is_leap_year(1900)
c = datetime.is_leap_year(2024)
d = datetime.is_leap_year(2023)
""", monkeypatch)
    assert env["a"] is True
    assert env["b"] is False
    assert env["c"] is True
    assert env["d"] is False


def test_days_in_month(monkeypatch):
    env = run("""
import datetime
feb_leap = datetime.days_in_month(2024, 2)
feb_nonleap = datetime.days_in_month(2023, 2)
jan = datetime.days_in_month(2023, 1)
""", monkeypatch)
    assert env["feb_leap"] == 29
    assert env["feb_nonleap"] == 28
    assert env["jan"] == 31


def test_is_valid_date(monkeypatch):
    env = run("""
import datetime
v1 = datetime.is_valid_date(2023, 12, 31)
v2 = datetime.is_valid_date(2023, 2, 29)
v3 = datetime.is_valid_date(2024, 2, 29)
""", monkeypatch)
    assert env["v1"] is True
    assert env["v2"] is False
    assert env["v3"] is True


def test_iso_date(monkeypatch):
    env = run("""
import datetime
s = datetime.iso_date(2023, 6, 5)
""", monkeypatch)
    assert env["s"] == "2023-06-05"


def test_weekday(monkeypatch):
    env = run("""
import datetime
wd = datetime.weekday(2023, 1, 2)
""", monkeypatch)
    # 2023-01-02 is a Monday = 0
    assert env["wd"] == 0


def test_date_diff(monkeypatch):
    env = run("""
import datetime
diff = datetime.date_diff_ymd(2023, 1, 1, 2023, 1, 11)
""", monkeypatch)
    assert env["diff"] == 10


def test_date_add(monkeypatch):
    env = run("""
import datetime
result = datetime.date_add_ymd(2023, 12, 25, 7)
""", monkeypatch)
    # tuple (y, m, d)
    assert env["result"] == (2024, 1, 1)


def test_compare_dates(monkeypatch):
    env = run("""
import datetime
earlier = datetime.compare_ymd(2022, 1, 1, 2023, 1, 1)
equal = datetime.compare_ymd(2023, 6, 1, 2023, 6, 1)
later = datetime.compare_ymd(2024, 1, 1, 2023, 1, 1)
""", monkeypatch)
    assert env["earlier"] == -1
    assert env["equal"] == 0
    assert env["later"] == 1
