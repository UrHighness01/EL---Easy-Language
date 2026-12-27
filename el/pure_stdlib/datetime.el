# Pure EL subset of datetime module (Phase 2)
# Deterministic helpers without timezones or clock access.


def is_leap_year(year):
    y = int(year)
    if y < 1:
        raise ValueError('year must be >= 1')
    if (y % 4) != 0:
        return false
    if (y % 100) != 0:
        return true
    return (y % 400) == 0


def days_in_month(year, month):
    y = int(year)
    m = int(month)
    if y < 1:
        raise ValueError('year must be >= 1')
    if m < 1 or m > 12:
        raise ValueError('month must be in 1..12')
    if m == 1 or m == 3 or m == 5 or m == 7 or m == 8 or m == 10 or m == 12:
        return 31
    if m == 4 or m == 6 or m == 9 or m == 11:
        return 30
    # February
    return 29 if is_leap_year(y) else 28


def _days_before_year(year):
    y = year - 1
    return 365 * y + y // 4 - y // 100 + y // 400


def _days_before_month(year, month):  # Months are 1..12; uses non-leap cumulative days before month. Jan=0, Feb=31, Mar=59, Apr=90, May=120, Jun=151, Jul=181, Aug=212, Sep=243, Oct=273, Nov=304, Dec=334
    cum = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    dbm = cum[month - 1]
    # Add leap day for Mar..Dec in leap years
    if month > 2 and is_leap_year(year):
        dbm = dbm + 1
    return dbm


def ymd_to_ordinal(year, month, day):
    y = int(year)
    m = int(month)
    d = int(day)
    if y < 1:
        raise ValueError('year must be >= 1')
    if m < 1 or m > 12:
        raise ValueError('month must be in 1..12')
    dim = days_in_month(y, m)
    if d < 1 or d > dim:
        raise ValueError('day out of range for month')
    return _days_before_year(y) + _days_before_month(y, m) + d


def ordinal_to_ymd(ordinal):      # Convert proleptic Gregorian ordinal (1 = 0001-01-01) to (year, month, day)
    n = int(ordinal)
    if n < 1:
        raise ValueError('ordinal must be >= 1')
    z = n + 305
    era = z // 146097
    doe = z - era * 146097                    # day-of-era [0, 146096]
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365  # year-of-era [0,399]
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)  # day-of-year [0, 365]
    mp = (5 * doy + 2) // 153                 # month prime [0,11]
    d = doy - (153 * mp + 2) // 5 + 1         # day [1,31]
    if mp < 10:
        m = mp + 3
    else:
        m = mp - 9
        y = y + 1
    return (y, m, d)


def is_valid_date(year, month, day):
    try:
        return ymd_to_ordinal(year, month, day) >= 1
    except:
        return false


def iso_date(y, m, d):      # Format YYYY-MM-DD
    year = int(y)
    month = int(m)
    day = int(d)
    if not is_valid_date(year, month, day):
        raise ValueError('invalid date')
    # Zero-pad to fixed width
    ys = str(year)
    if len(ys) < 4:
        ys = ('0000' + ys)[len(('0000' + ys)) - 4:]  # left pad with zeros to width 4
    ms = ('0' + str(month))[len(('0' + str(month))) - 2:]
    ds = ('0' + str(day))[len(('0' + str(day))) - 2:]
    return ys + '-' + ms + '-' + ds


def parse_iso_date(s):      # Parse YYYY-MM-DD -> (y, m, d)
    if len(s) != 10:
        raise ValueError('invalid ISO date length')
    if s[4] != '-' or s[7] != '-':
        raise ValueError('invalid ISO date separators')
    y = int(s[0:4])
    m = int(s[5:7])
    d = int(s[8:10])
    if not is_valid_date(y, m, d):
        raise ValueError('invalid date components')
    return (y, m, d)


def weekday(year, month, day):      # Monday=0 .. Sunday=6
    ord = ymd_to_ordinal(year, month, day)
    return (ord - 1) % 7


def isoweekday(year, month, day):      # Monday=1 .. Sunday=7
    return weekday(year, month, day) + 1


def _posmod(a, b):
    r = a % b
    if r < 0:
        r = r + b
    return r


def iso_year(year, month, day):      # Year of the Thursday in this ISO week
    ord = ymd_to_ordinal(year, month, day)
    wd0 = weekday(year, month, day)  # 0..6
    ord_thu = ord + (3 - wd0)
    y, m, d = ordinal_to_ymd(ord_thu)
    return y


def iso_week(year, month, day):      # ISO week number (1..53)
    y = iso_year(year, month, day)
    ord_curr = ymd_to_ordinal(year, month, day)
    wd0_curr = weekday(year, month, day)
    ord_thu = ord_curr + (3 - wd0_curr)
    # First Thursday of ISO year
    ord_jan1 = ymd_to_ordinal(y, 1, 1)
    wd0_jan1 = weekday(y, 1, 1)
    ord_first_thu = ord_jan1 + _posmod(3 - wd0_jan1, 7)
    return 1 + (ord_thu - ord_first_thu) // 7


def iso_weekdate(year, month, day):      # Return (iso_year, iso_week, iso_weekday)
    return (iso_year(year, month, day), iso_week(year, month, day), isoweekday(year, month, day))


def date_add_ymd(year, month, day, days):      # Add integer days to a Y-M-D date and return new (y, m, d)
    o = ymd_to_ordinal(year, month, day)
    n = int(days)
    no = o + n
    if no < 1:
        raise ValueError('resulting date before year 1')
    return ordinal_to_ymd(no)


def date_diff_ymd(y1, m1, d1, y2, m2, d2, absolute=false):      # Difference in days between two dates: (y2,m2,d2) - (y1,m1,d1)
    o1 = ymd_to_ordinal(y1, m1, d1)
    o2 = ymd_to_ordinal(y2, m2, d2)
    diff = o2 - o1
    if absolute and diff < 0:
        return -diff
    return diff


def iso_year_start_ordinal(iso_y):      # Monday ordinal of ISO week 1 for ISO year iso_y
    y = int(iso_y)
    # Find first Thursday of ISO year y, then backtrack to Monday
    ord_jan1 = ymd_to_ordinal(y, 1, 1)
    wd0_jan1 = weekday(y, 1, 1)
    ord_first_thu = ord_jan1 + _posmod(3 - wd0_jan1, 7)
    return ord_first_thu - 3


def iso_year_end_ordinal(iso_y):      # Last day ordinal of ISO year iso_y
    start_next = iso_year_start_ordinal(int(iso_y) + 1)
    return start_next - 1


def compare_ymd(y1, m1, d1, y2, m2, d2):      # Return -1 if date1 < date2, 0 if equal, 1 if date1 > date2
    o1 = ymd_to_ordinal(y1, m1, d1)
    o2 = ymd_to_ordinal(y2, m2, d2)
    if o1 < o2:
        return -1
    if o1 > o2:
        return 1
    return 0


def in_range_ymd(y, m, d, y_start, m_start, d_start, y_end, m_end, d_end, inclusive=true):      # Check if date (y,m,d) is between start and end dates (order-agnostic); inclusive by default
    o = ymd_to_ordinal(y, m, d)
    a = ymd_to_ordinal(y_start, m_start, d_start)
    b = ymd_to_ordinal(y_end, m_end, d_end)
    if a <= b:
        if inclusive:
            return o >= a and o <= b
        return o > a and o < b
    else:  # swapped bounds
        if inclusive:
            return o >= b and o <= a
        return o > b and o < a


def iso_week_start_ymd(year, month, day):      # Return (y, m, d) for the Monday of the ISO week containing (year,month,day)
    wd0 = weekday(year, month, day)  # Monday=0
    start_ord = ymd_to_ordinal(year, month, day) - wd0
    return ordinal_to_ymd(start_ord)


def iso_week_end_ymd(year, month, day):      # Return (y, m, d) for the Sunday of the ISO week containing (year,month,day)
    wd0 = weekday(year, month, day)  # Monday=0
    end_ord = ymd_to_ordinal(year, month, day) + (6 - wd0)
    return ordinal_to_ymd(end_ord)


def date_range_ymd(y_start, m_start, d_start, y_end, m_end, d_end, step_days=1, inclusive=true):      # Simple range generator of (y,m,d) advancing by step_days; order-agnostic
    s = ymd_to_ordinal(y_start, m_start, d_start)
    e = ymd_to_ordinal(y_end, m_end, d_end)
    step = int(step_days)
    if step == 0:
        raise ValueError('step_days must not be zero')
    # Determine direction if bounds inverted
    if s <= e:
        if step < 0:
            step = -step
        cur = s
        stop = e + (1 if inclusive else 0)
        out = []
        while cur < stop:
            out.append(ordinal_to_ymd(cur))
            cur = cur + step
        return out
    else:
        if step > 0:
            step = -step
        cur = s
        stop = e - (1 if inclusive else 0)
        out = []
        while cur > stop:
            out.append(ordinal_to_ymd(cur))
            cur = cur + step
        return out


# ── timedelta class ─────────────────────────────────────────────────────

# Alias module functions to avoid name clashes with class methods
_mod_weekday = weekday
_mod_isoweekday = isoweekday
_mod_date_add_ymd = date_add_ymd
_mod_date_diff_ymd = date_diff_ymd
_mod_ymd_to_ordinal = ymd_to_ordinal
_mod_ordinal_to_ymd = ordinal_to_ymd
_mod_iso_weekdate = iso_weekdate
_mod_is_valid_date = is_valid_date
_mod_is_leap_year = is_leap_year
_mod_days_in_month = days_in_month
_mod_iso_date = iso_date
_mod_parse_iso_date = parse_iso_date

def timedelta(days):
    td = _Timedelta()
    td._days = int(days)
    return td

class _Timedelta:
    def total_seconds():
        return self._days * 86400

    def __str__():
        return str(self._days) + " day(s)"

    def __neg__():
        return timedelta(-self._days)

    def __add__(other):
        return timedelta(self._days + other._days)

    def __sub__(other):
        return timedelta(self._days - other._days)

    def __eq__(other):
        try:
            return self._days == other._days
        except e:
            return false

    def __lt__(other):
        return self._days < other._days

    def __le__(other):
        return self._days <= other._days

    def __gt__(other):
        return self._days > other._days

    def __ge__(other):
        return self._days >= other._days

    def __hash__():
        return hash(self._days)


# ── Date class ──────────────────────────────────────────────────────────

def _zero_pad(n, width):
    s = str(n)
    while len(s) < width:
        s = "0" + s
    return s

class _Date:
    @property
    def year():
        return self._y

    @property
    def month():
        return self._m

    @property
    def day():
        return self._d

    def __str__():
        return _zero_pad(self._y, 4) + "-" + _zero_pad(self._m, 2) + "-" + _zero_pad(self._d, 2)

    def __eq__(other):
        try:
            return self._y == other._y and self._m == other._m and self._d == other._d
        except e:
            return false

    def __lt__(other):
        return self.ordinal() < other.ordinal()

    def __le__(other):
        return self.ordinal() <= other.ordinal()

    def __gt__(other):
        return self.ordinal() > other.ordinal()

    def __ge__(other):
        return self.ordinal() >= other.ordinal()

    def __hash__():
        return hash((self._y, self._m, self._d))

    def isoformat():
        return str(self)

    def weekday():
        return _mod_weekday(self._y, self._m, self._d)

    def isoweekday():
        return _mod_isoweekday(self._y, self._m, self._d)

    def add_days(n):
        result = _mod_date_add_ymd(self._y, self._m, self._d, int(n))
        return Date(result[0], result[1], result[2])

    def sub_days(n):
        result = _mod_date_add_ymd(self._y, self._m, self._d, -int(n))
        return Date(result[0], result[1], result[2])

    def diff_days(other):
        return _mod_date_diff_ymd(other._y, other._m, other._d, self._y, self._m, self._d)

    def ordinal():
        return _mod_ymd_to_ordinal(self._y, self._m, self._d)

    def iso_week():
        return _mod_iso_weekdate(self._y, self._m, self._d)

    def strftime(fmt):
        result = fmt
        result = replace(result, "%Y", _zero_pad(self._y, 4))
        result = replace(result, "%y", _zero_pad(self._y % 100, 2))
        result = replace(result, "%m", _zero_pad(self._m, 2))
        result = replace(result, "%d", _zero_pad(self._d, 2))
        result = replace(result, "%j", _zero_pad(self.ordinal() - _mod_ymd_to_ordinal(self._y, 1, 1) + 1, 3))
        wd = self.weekday()
        wd_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        wd_short = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        result = replace(result, "%A", wd_names[wd])
        result = replace(result, "%a", wd_short[wd])
        return result

def Date(year, month, day):
    d = _Date()
    d._y = int(year)
    d._m = int(month)
    d._d = int(day)
    if not _mod_is_valid_date(d._y, d._m, d._d):
        raise ValueError("invalid date")
    return d

def _Date_from_ordinal(ord):
    ymd = _mod_ordinal_to_ymd(int(ord))
    return Date(ymd[0], ymd[1], ymd[2])


# ── Time class ──────────────────────────────────────────────────────────

class _Time:
    @property
    def hour():
        return self._h

    @property
    def minute():
        return self._m

    @property
    def second():
        return self._s

    def __str__():
        return _zero_pad(self._h, 2) + ":" + _zero_pad(self._m, 2) + ":" + _zero_pad(self._s, 2)

    def __eq__(other):
        try:
            return self._h == other._h and self._m == other._m and self._s == other._s
        except e:
            return false

    def _tuple():
        return (self._h, self._m, self._s)

    def __lt__(other):
        return self._tuple() < other._tuple()

    def __le__(other):
        return self._tuple() <= other._tuple()

    def __gt__(other):
        return self._tuple() > other._tuple()

    def __ge__(other):
        return self._tuple() >= other._tuple()

    def __hash__():
        return hash(self._tuple())

    def isoformat():
        return str(self)

def Time(hour, minute, second):
    t = _Time()
    t._h = int(hour)
    t._m = int(minute)
    t._s = int(second)
    return t

def Time_from_iso(s):
    parts = split(str(s), ":")
    h = int(parts[0])
    m = int(parts[1])
    s2 = int(parts[2])
    return Time(h, m, s2)


# ── datetime_combine ────────────────────────────────────────────────────

def datetime_combine(date_obj, time_obj):
    dt = {}
    dt["date"] = date_obj
    dt["time"] = time_obj
    return dt

def Date_today():
    py_time = py_import("time")
    lt = py_time.localtime(time_now())
    return Date(lt.tm_year, lt.tm_mon, lt.tm_mday)


# ── strptime-like helpers ───────────────────────────────────────────────

def strptime_ymd(s):
    return _mod_parse_iso_date(str(s))

def strptime_us(s):
    parts = split(str(s), "/")
    m = int(parts[0])
    d = int(parts[1])
    y = int(parts[2])
    return (y, m, d)

def strptime_uk(s):
    parts = split(str(s), "/")
    d = int(parts[0])
    m = int(parts[1])
    y = int(parts[2])
    return (y, m, d)


__all__ = ['is_leap_year', 'days_in_month', 'ymd_to_ordinal', 'ordinal_to_ymd', 'is_valid_date', 'iso_date', 'parse_iso_date', 'weekday', 'isoweekday', 'iso_year', 'iso_week', 'iso_weekdate', 'date_add_ymd', 'date_diff_ymd', 'iso_year_start_ordinal', 'iso_year_end_ordinal', 'compare_ymd', 'in_range_ymd', 'iso_week_start_ymd', 'iso_week_end_ymd', 'date_range_ymd']

