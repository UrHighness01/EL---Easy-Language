# Pure EL calendar - minimal drop-in for the parts of Python's calendar
# module that come up in practice, built on datetime.el's own date
# arithmetic (is_leap_year/days_in_month/weekday) rather than a
# reimplementation.

import datetime

MONDAY = 0
TUESDAY = 1
WEDNESDAY = 2
THURSDAY = 3
FRIDAY = 4
SATURDAY = 5
SUNDAY = 6

month_name = ["", "January", "February", "March", "April", "May", "June",
              "July", "August", "September", "October", "November", "December"]

month_abbr = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Monday-first, matching real Python's default (calendar.setfirstweekday
# isn't implemented, so this is fixed).
day_name = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
day_abbr = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

JANUARY = 1
FEBRUARY = 2
MARCH = 3
APRIL = 4
MAY = 5
JUNE = 6
JULY = 7
AUGUST = 8
SEPTEMBER = 9
OCTOBER = 10
NOVEMBER = 11
DECEMBER = 12

# EL can't subclass a builtin exception type, so these are plain aliases
# rather than real IllegalMonthError/IllegalWeekdayError subclasses -
# `except ValueError:` still catches them, matching the common case.
IllegalMonthError = ValueError
IllegalWeekdayError = ValueError
error = ValueError

def isleap(year):
    return datetime.is_leap_year(year)

def leapdays(y1, y2):
    # Number of leap years in the range [y1, y2), matching real Python.
    y1 = y1 - 1
    y2 = y2 - 1

    def _leaps_before(y):
        return y // 4 - y // 100 + y // 400

    return _leaps_before(y2) - _leaps_before(y1)

def weekday(year, month, day):
    # Computed directly (Sakamoto's algorithm) rather than delegating to
    # the `datetime` module's own weekday() - which name resolves
    # differently depending on EL_PURE_STDLIB (pure_stdlib's datetime.el
    # exports a module-level weekday(year, month, day), but the default
    # FFI el/stdlib/datetime.py exports a same-named weekday(dt_obj)
    # taking a single date/datetime object instead), so this module
    # can't safely assume either signature. 0=Monday .. 6=Sunday,
    # matching real Python's calendar.weekday().
    t = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4]
    y = year
    m = month
    if m < 3:
        y = y - 1
    w = (y + y // 4 - y // 100 + y // 400 + t[m - 1] + day) % 7
    return (w + 6) % 7

def monthrange(year, month):
    first_weekday = weekday(year, month, 1)
    num_days = datetime.days_in_month(year, month)
    return (first_weekday, num_days)

class Calendar:
    # Minimal OOP wrapper matching real Python's calendar.Calendar for
    # the common itermonthdays()/itermonthdays2() use case: iterating a
    # month's days padded to full Monday-first weeks, with 0 standing
    # in for a padding day outside the month.
    def __init__(firstweekday=0):
        self.firstweekday = firstweekday

    def itermonthdays(year, month):
        first_weekday = weekday(year, month, 1)
        num_days = datetime.days_in_month(year, month)
        lead = (first_weekday - self.firstweekday) % 7
        result = []
        i = 0
        while i < lead:
            result = append(result, 0)
            i = i + 1
        day = 1
        while day <= num_days:
            result = append(result, day)
            day = day + 1
        while len(result) % 7 != 0:
            result = append(result, 0)
        return result

    def itermonthdays2(year, month):
        first_weekday = weekday(year, month, 1)
        days = self.itermonthdays(year, month)
        lead = (first_weekday - self.firstweekday) % 7
        result = []
        i = 0
        while i < len(days):
            wd = (self.firstweekday + i) % 7
            result = append(result, (days[i], wd))
            i = i + 1
        return result

    def monthdayscalendar(year, month):
        days = self.itermonthdays(year, month)
        weeks = []
        i = 0
        while i < len(days):
            weeks = append(weeks, days[i:i + 7])
            i = i + 7
        return weeks

_firstweekday = 0

def firstweekday():
    return _firstweekday

def setfirstweekday(wd):
    global _firstweekday
    _firstweekday = wd

def monthcalendar(year, month):
    c = Calendar(_firstweekday)
    return c.monthdayscalendar(year, month)

def _day_header():
    abbrs = []
    i = 0
    while i < 7:
        abbrs = append(abbrs, day_abbr[(_firstweekday + i) % 7][0:2])
        i = i + 1
    return " ".join(abbrs)

def _format_week(week):
    cells = []
    for day in week:
        if day == 0:
            cells = append(cells, "  ")
        else:
            cells = append(cells, str(day).rjust(2))
    return " ".join(cells).rstrip()

class TextCalendar:
    def __init__(firstweekday=0):
        self.firstweekday = firstweekday

    def formatmonth(year, month):
        c = Calendar(self.firstweekday)
        weeks = c.monthdayscalendar(year, month)
        title = (month_name[month] + " " + str(year)).center(20).rstrip()
        abbrs = []
        i = 0
        while i < 7:
            abbrs = append(abbrs, day_abbr[(self.firstweekday + i) % 7][0:2])
            i = i + 1
        lines = [title, " ".join(abbrs)]
        for week in weeks:
            lines = append(lines, _format_week(week))
        return "\n".join(lines) + "\n"

def month(year, mon):
    return TextCalendar(_firstweekday).formatmonth(year, mon)

__all__ = ['MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY', 'SUNDAY',
           'month_name', 'month_abbr', 'day_name', 'day_abbr',
           'isleap', 'leapdays', 'weekday', 'monthrange', 'Calendar',
           'firstweekday', 'setfirstweekday', 'monthcalendar', 'month', 'TextCalendar',
           'JANUARY', 'FEBRUARY', 'MARCH', 'APRIL', 'MAY', 'JUNE', 'JULY', 'AUGUST',
           'SEPTEMBER', 'OCTOBER', 'NOVEMBER', 'DECEMBER',
           'IllegalMonthError', 'IllegalWeekdayError', 'error']
