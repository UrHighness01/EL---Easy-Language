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
    return datetime.weekday(year, month, day)

def monthrange(year, month):
    first_weekday = weekday(year, month, 1)
    num_days = datetime.days_in_month(year, month)
    return (first_weekday, num_days)

__all__ = ['MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY', 'SUNDAY',
           'month_name', 'month_abbr', 'day_name', 'day_abbr',
           'isleap', 'leapdays', 'weekday', 'monthrange']
