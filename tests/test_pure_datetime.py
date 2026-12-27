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


# ── timedelta class ───────────────────────────────────────────────────────────

def test_timedelta_days(monkeypatch):
    env = run("""
import datetime
td = datetime.timedelta(5)
d = td._days
""", monkeypatch)
    assert env["d"] == 5


def test_timedelta_zero(monkeypatch):
    env = run("""
import datetime
td = datetime.timedelta(0)
d = td._days
""", monkeypatch)
    assert env["d"] == 0


def test_timedelta_sub_days(monkeypatch):
    env = run("""
import datetime
td = datetime.timedelta(-3)
d = td._days
""", monkeypatch)
    assert env["d"] == -3


def test_timedelta_total_seconds(monkeypatch):
    env = run("""
import datetime
td = datetime.timedelta(2)
ts = td.total_seconds()
""", monkeypatch)
    assert env["ts"] == 172800


# ── Date class ────────────────────────────────────────────────────────────────

def test_date_creation(monkeypatch):
    env = run("""
import datetime
d = datetime.Date(2024, 3, 15)
y = d.year
m = d.month
dy = d.day
""", monkeypatch)
    assert env["y"] == 2024
    assert env["m"] == 3
    assert env["dy"] == 15


def test_date_str(monkeypatch):
    env = run("""
import datetime
d = datetime.Date(2024, 3, 15)
s = str(d)
""", monkeypatch)
    assert env["s"] == "2024-03-15"


def test_date_weekday(monkeypatch):
    env = run("""
import datetime
d = datetime.Date(2023, 1, 2)
wd = d.weekday()
""", monkeypatch)
    # 2023-01-02 is Monday = 0
    assert env["wd"] == 0


def test_date_add_days(monkeypatch):
    env = run("""
import datetime
d = datetime.Date(2023, 12, 25)
d2 = d.add_days(7)
y = d2.year
m = d2.month
dy = d2.day
""", monkeypatch)
    assert env["y"] == 2024
    assert env["m"] == 1
    assert env["dy"] == 1


def test_date_sub_days(monkeypatch):
    env = run("""
import datetime
d = datetime.Date(2024, 1, 1)
d2 = d.sub_days(1)
y = d2.year
m = d2.month
dy = d2.day
""", monkeypatch)
    assert env["y"] == 2023
    assert env["m"] == 12
    assert env["dy"] == 31


def test_date_diff(monkeypatch):
    env = run("""
import datetime
d1 = datetime.Date(2024, 1, 10)
d2 = datetime.Date(2024, 1, 1)
diff = d1.diff_days(d2)
""", monkeypatch)
    assert env["diff"] == 9


def test_date_eq(monkeypatch):
    env = run("""
import datetime
d1 = datetime.Date(2024, 1, 1)
d2 = datetime.Date(2024, 1, 1)
d3 = datetime.Date(2024, 1, 2)
eq = d1 == d2
neq = d1 == d3
""", monkeypatch)
    assert env["eq"] is True
    assert env["neq"] is False


def test_date_ordering_and_hash(monkeypatch):
    env = run("""
import datetime
d1 = datetime.Date(2024, 1, 1)
d2 = datetime.Date(2024, 1, 2)
d3 = datetime.Date(2024, 1, 1)
lt = d1 < d2
le = d1 <= d3
gt = d2 > d1
ge = d2 >= d3
sorted_dates = sorted([d2, d1])
sorted_iso = [d.isoformat() for d in sorted_dates]
same_hash = hash(d1) == hash(d3)
s = {d1, d2, d3}
set_len = len(s)
""", monkeypatch)
    assert env["lt"] is True
    assert env["le"] is True
    assert env["gt"] is True
    assert env["ge"] is True
    assert env["sorted_iso"] == ["2024-01-01", "2024-01-02"]
    assert env["same_hash"] is True
    assert env["set_len"] == 2


def test_date_isoformat(monkeypatch):
    env = run("""
import datetime
d = datetime.Date(2024, 3, 15)
s = d.isoformat()
""", monkeypatch)
    assert env["s"] == "2024-03-15"


def test_date_today(monkeypatch):
    env = run("""
import datetime
d = datetime.Date_today()
y = d.year
""", monkeypatch)
    assert env["y"] >= 2024


# ── Time class ────────────────────────────────────────────────────────────────

def test_time_creation(monkeypatch):
    env = run("""
import datetime
t = datetime.Time(14, 30, 45)
h = t.hour
m = t.minute
s = t.second
""", monkeypatch)
    assert env["h"] == 14
    assert env["m"] == 30
    assert env["s"] == 45


def test_time_str(monkeypatch):
    env = run("""
import datetime
t = datetime.Time(9, 5, 3)
s = str(t)
""", monkeypatch)
    assert env["s"] == "09:05:03"


def test_time_midnight(monkeypatch):
    env = run("""
import datetime
t = datetime.Time(0, 0, 0)
s = str(t)
""", monkeypatch)
    assert env["s"] == "00:00:00"


def test_time_eq(monkeypatch):
    env = run("""
import datetime
t1 = datetime.Time(10, 30, 0)
t2 = datetime.Time(10, 30, 0)
t3 = datetime.Time(10, 31, 0)
eq = t1 == t2
neq = t1 == t3
""", monkeypatch)
    assert env["eq"] is True
    assert env["neq"] is False


def test_time_ordering_and_hash(monkeypatch):
    env = run("""
import datetime
t1 = datetime.Time(9, 0, 0)
t2 = datetime.Time(10, 30, 0)
t3 = datetime.Time(9, 0, 0)
lt = t1 < t2
le = t1 <= t3
gt = t2 > t1
ge = t2 >= t3
same_hash = hash(t1) == hash(t3)
s = {t1, t2, t3}
set_len = len(s)
""", monkeypatch)
    assert env["lt"] is True
    assert env["le"] is True
    assert env["gt"] is True
    assert env["ge"] is True
    assert env["same_hash"] is True
    assert env["set_len"] == 2


def test_timedelta_ordering_and_hash(monkeypatch):
    env = run("""
import datetime
td1 = datetime.timedelta(2)
td2 = datetime.timedelta(5)
td3 = datetime.timedelta(2)
lt = td1 < td2
le = td1 <= td3
gt = td2 > td1
ge = td2 >= td3
eq = td1 == td3
same_hash = hash(td1) == hash(td3)
s = {td1, td2, td3}
set_len = len(s)
""", monkeypatch)
    assert env["lt"] is True
    assert env["le"] is True
    assert env["gt"] is True
    assert env["ge"] is True
    assert env["eq"] is True
    assert env["same_hash"] is True
    assert env["set_len"] == 2


# ── datetime combine ──────────────────────────────────────────────────────────

def test_datetime_combine(monkeypatch):
    env = run("""
import datetime
d = datetime.Date(2024, 6, 13)
t = datetime.Time(14, 30, 0)
dt = datetime.datetime_combine(d, t)
has_date = "date" in dt
has_time = "time" in dt
""", monkeypatch)
    assert env["has_date"] is True
    assert env["has_time"] is True


# ── strptime-like ─────────────────────────────────────────────────────────────

def test_strptime_iso(monkeypatch):
    env = run("""
import datetime
parts = datetime.strptime_ymd("2024-03-15")
y = parts[0]
m = parts[1]
d = parts[2]
""", monkeypatch)
    assert env["y"] == 2024
    assert env["m"] == 3
    assert env["d"] == 15


def test_strptime_us(monkeypatch):
    env = run("""
import datetime
parts = datetime.strptime_us("03/15/2024")
y = parts[0]
m = parts[1]
d = parts[2]
""", monkeypatch)
    assert env["y"] == 2024
    assert env["m"] == 3
    assert env["d"] == 15


def test_strptime_uk(monkeypatch):
    env = run("""
import datetime
parts = datetime.strptime_uk("15/03/2024")
y = parts[0]
m = parts[1]
d = parts[2]
""", monkeypatch)
    assert env["m"] == 3
    assert env["d"] == 15
