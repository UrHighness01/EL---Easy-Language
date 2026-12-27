# Pure EL Humanize Module
# Format numbers, file sizes, dates, and durations in human-readable form
#
# API:
#   humanize.intcomma(n) -> "1,234,567"
#   humanize.filesize(bytes) -> "1.23 MB"
#   humanize.pluralize(n, singular, plural) -> "2 items"
#   humanize.ordinal(n) -> "1st", "2nd", "3rd", "4th"
#   humanize.naturalday(date_or_days) -> "today", "yesterday", "in 3 days"
#   humanize.metric(n) -> "1.23K", "4.56M"

def intcomma(n):
    s = str(int(n))
    result = ""
    count = 0
    i = len(s) - 1
    while i >= 0:
        if count > 0 and count % 3 == 0:
            result = "," + result
        result = s[i] + result
        count = count + 1
        i = i - 1
    return result

def filesize(bytes):
    b = int(bytes)
    if b < 1024:
        return str(b) + " B"
    if b < 1048576:
        val = b / 1024
        if round(val * 100) / 100 >= 1024:
            return _format_float(b / 1048576) + " MB"
        return _format_float(val) + " KB"
    if b < 1073741824:
        val = b / 1048576
        if round(val * 100) / 100 >= 1024:
            return _format_float(b / 1073741824) + " GB"
        return _format_float(val) + " MB"
    val = b / 1073741824
    return _format_float(val) + " GB"

def _format_float(f):
    s = str(round(f * 100) / 100)
    dots = find(s, ".")
    if dots < 0:
        return s + ".00"
    frac = s[dots + 1:]
    if len(frac) < 2:
        s = s + "0"
    return s[0:dots + 3]

def pluralize(n, singular, plural=null):
    if int(n) == 1:
        return str(n) + " " + str(singular)
    if plural == null:
        return str(n) + " " + str(singular) + "s"
    return str(n) + " " + str(plural)

def ordinal(n):
    num = int(n)
    magnitude = abs(num)
    last_two = magnitude % 100
    if last_two >= 11 and last_two <= 13:
        return str(num) + "th"
    last = magnitude % 10
    if last == 1:
        return str(num) + "st"
    if last == 2:
        return str(num) + "nd"
    if last == 3:
        return str(num) + "rd"
    return str(num) + "th"

def naturalday(days_ago):
    d = int(days_ago)
    if d == 0:
        return "today"
    if d == -1:
        return "yesterday"
    if d == 1:
        return "tomorrow"
    if d < 0:
        return str(-d) + " days ago"
    return "in " + str(d) + " days"

def metric(n):
    num = float(n)
    magnitude = abs(num)
    if magnitude < 1000:
        return str(round(num * 100) / 100)
    if magnitude < 1000000:
        return _format_metric(num / 1000) + "K"
    if magnitude < 1000000000:
        return _format_metric(num / 1000000) + "M"
    return _format_metric(num / 1000000000) + "B"

def _format_metric(f):
    s = str(round(f * 10) / 10)
    if "." in s:
        dots = find(s, ".")
        if len(s) > dots + 2:
            s = s[0:dots + 2]
    return s

def apnumber(n):
    num = abs(int(n))
    words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    if num < len(words):
        return words[num]
    return str(num)

def naturaltime(seconds_ago):
    s = int(seconds_ago)
    if s < 0:
        return "in the future"
    if s < 60:
        return "just now"
    if s < 3600:
        m = s // 60
        if m == 1:
            return "1 minute ago"
        return str(m) + " minutes ago"
    if s < 86400:
        h = s // 3600
        if h == 1:
            return "1 hour ago"
        return str(h) + " hours ago"
    d = s // 86400
    return naturalday(-d)
