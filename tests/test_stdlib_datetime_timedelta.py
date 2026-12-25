"""Regression test: datetime.timedelta wasn't exported from the EL
datetime module at all ("Attribute 'timedelta' not found"), even
though date()/datetime() already return real dt.date/dt.datetime
objects that support +/- with a timedelta.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_timedelta_exported_and_usable_with_date_arithmetic(monkeypatch):
    interp = run("""
import datetime
d1 = datetime.date(2024, 1, 1)
d2 = datetime.date(2024, 3, 1)
diff_days = (d2 - d1).days
d3 = d1 + datetime.timedelta(days=10)
""", monkeypatch)
    assert interp.env.get("diff_days") == 60
    assert str(interp.env.get("d3")) == "2024-01-11"
