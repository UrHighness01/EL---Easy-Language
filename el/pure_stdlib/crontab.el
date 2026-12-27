# Pure EL Crontab Module - cron expression parsing and matching

def _parse_field(field, min_v, max_v):
    if field == "*":
        result = []
        i = min_v
        while i <= max_v:
            result = append(result, i)
            i = i + 1
        return result
    if "," in field:
        parts = split(field, ",")
        result = []
        i = 0
        while i < len(parts):
            vals = _parse_field(strip(parts[i]), min_v, max_v)
            j = 0
            while j < len(vals):
                result = append(result, vals[j])
                j = j + 1
            i = i + 1
        return result
    if "/" in field:
        parts = split(field, "/")
        base = _parse_field(parts[0], min_v, max_v)
        step = int(parts[1])
        result = []
        i = 0
        base_start = base[0]
        while i < len(base):
            if (base[i] - base_start) % step == 0:
                result = append(result, base[i])
            i = i + 1
        return result
    if "-" in field:
        parts = split(field, "-")
        lo = int(strip(parts[0]))
        hi = int(strip(parts[1]))
        result = []
        i = lo
        while i <= hi:
            result = append(result, i)
            i = i + 1
        return result
    return [int(field)]

def match_minute(expr, minute):
    values = _parse_field(expr, 0, 59)
    return minute in values

def match_hour(expr, hour):
    values = _parse_field(expr, 0, 23)
    return hour in values

def match_day(expr, day):
    values = _parse_field(expr, 1, 31)
    return day in values

def match_month(expr, month):
    values = _parse_field(expr, 1, 12)
    return month in values

def match_weekday(expr, weekday):
    values = _parse_field(expr, 0, 6)
    return weekday in values

def match_all(expr, minute, hour, day, month, weekday):
    parts = split(str(expr), " ")
    if len(parts) < 5:
        return false
    if not match_minute(parts[0], minute):
        return false
    if not match_hour(parts[1], hour):
        return false
    if not match_day(parts[2], day):
        return false
    if not match_month(parts[3], month):
        return false
    if not match_weekday(parts[4], weekday):
        return false
    return true

def next_run(expr, current_minute, current_hour, current_day, current_month, current_weekday, max_lookahead=525600):
    m = int(current_minute)
    h = int(current_hour)
    d = int(current_day)
    mo = int(current_month)
    wd = int(current_weekday)
    i = 0
    while i < int(max_lookahead):
        if match_all(expr, m, h, d, mo, wd):
            return [mo, d, h, m]
        m = m + 1
        if m >= 60:
            m = 0
            h = h + 1
        if h >= 24:
            h = 0
            d = d + 1
            wd = (wd + 1) % 7
        if d > 31:
            d = 1
            mo = mo + 1
        if mo > 12:
            mo = 1
        i = i + 1
    return null
