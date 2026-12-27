# Pure EL Duration Module — time duration formatting

def format(seconds):
    s = int(seconds)
    if s < 60:
        return str(s) + "s"
    if s < 3600:
        m = s // 60
        sec = s % 60
        if sec == 0:
            return str(m) + "m"
        return str(m) + "m " + str(sec) + "s"
    if s < 86400:
        h = s // 3600
        rem = s % 3600
        m = rem // 60
        if m == 0:
            return str(h) + "h"
        return str(h) + "h " + str(m) + "m"
    d = s // 86400
    rem = s % 86400
    h = rem // 3600
    if h == 0:
        return str(d) + "d"
    return str(d) + "d " + str(h) + "h"

def parse(s):
    result = 0
    current = ""
    negative = false
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "-" and current == "":
            negative = true
        elif ch >= "0" and ch <= "9":
            current = current + ch
        else:
            val = int(current) if current != "" else 0
            if ch == "s":
                result = result + val
            elif ch == "m":
                result = result + val * 60
            elif ch == "h":
                result = result + val * 3600
            elif ch == "d":
                result = result + val * 86400
            current = ""
        i = i + 1
    if negative:
        return -result
    return result

def short(seconds):
    s = int(seconds)
    if s < 60:
        return str(s) + "s"
    if s < 3600:
        return str(s // 60) + "m"
    if s < 86400:
        return str(s // 3600) + "h"
    return str(s // 86400) + "d"

def human_readable(seconds):
    s = int(seconds)
    if s < 60:
        return str(s) + " second(s)"
    if s < 3600:
        return str(s // 60) + " minute(s)"
    if s < 86400:
        return str(s // 3600) + " hour(s)"
    return str(s // 86400) + " day(s)"

def between(start, end):
    diff = end - start
    if diff >= 0:
        return format(diff)
    return "-" + format(-diff)

def ago(seconds_ago):
    s = int(seconds_ago)
    if s < 10:
        return "just now"
    if s < 60:
        return str(s) + " seconds ago"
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
    if d == 1:
        return "1 day ago"
    return str(d) + " days ago"
