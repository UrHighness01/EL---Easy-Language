"""Regression tests:
1. calendar.weekday()/calendar.monthrange() delegated to the `datetime`
   module's own weekday() function by name, but which implementation
   that resolves to depends on EL_PURE_STDLIB: pure_stdlib's datetime.el
   exports weekday(year, month, day), while the default FFI
   el/stdlib/datetime.py exports a same-named weekday(dt_obj) taking a
   single date/datetime object instead ("weekday() takes 1 positional
   argument but 3 were given"). Fixed by computing it directly via
   Sakamoto's algorithm instead, decoupled from either datetime module's
   API.
2. calendar.Calendar() ("Attribute 'Calendar' not found") wasn't
   exported at all, despite real Python's calendar module exposing it
   for the common itermonthdays()/itermonthdays2()/monthdayscalendar()
   month-iteration use case.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_weekday_and_monthrange_match_real_python(capsys):
    code = """
import calendar
print(calendar.weekday(2024, 1, 1))
print(calendar.monthrange(2024, 2))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["0", "(3, 29)"]


def test_calendar_class_itermonthdays(capsys):
    code = """
import calendar
cal = calendar.Calendar()
print(list(cal.itermonthdays(2024, 1)))
print(cal.monthdayscalendar(2024, 1))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 0, 0, 0, 0]",
        "[[1, 2, 3, 4, 5, 6, 7], [8, 9, 10, 11, 12, 13, 14], [15, 16, 17, 18, 19, 20, 21], [22, 23, 24, 25, 26, 27, 28], [29, 30, 31, 0, 0, 0, 0]]",
    ]
