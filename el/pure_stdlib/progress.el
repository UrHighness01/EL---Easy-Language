# Pure EL Progress Module
# Advanced progress bar and spinner display for terminal tools

def bar(current, total, width=30, fill="=", empty=" ", head=">"):
    pct = (int(current) * 100) // int(total)
    filled = (int(current) * width) // int(total)
    result = "["
    i = 0
    while i < width:
        if i < filled:
            result = result + fill
        elif i == filled:
            result = result + head
        else:
            result = result + empty
        i = i + 1
    result = result + "] " + str(pct) + "%"
    return result

def bar_with_label(current, total, label="", width=30):
    label_part = ""
    if label != "":
        label_part = str(label) + ": "
    return label_part + bar(current, total, width)

def bytes_bar(current, total, width=30):
    def _fmt_bytes(b):
        if b < 1024:
            return str(b) + "B"
        if b < 1048576:
            return str(round(b / 1024 * 10) / 10) + "KB"
        if b < 1073741824:
            return str(round(b / 1048576 * 10) / 10) + "MB"
        return str(round(b / 1073741824 * 10) / 10) + "GB"

    c = _fmt_bytes(int(current))
    t = _fmt_bytes(int(total))
    pct = (int(current) * 100) // int(total)
    filled = (int(current) * width) // int(total)
    result = "["
    i = 0
    while i < width:
        if i < filled:
            result = result + "="
        elif i == filled:
            result = result + ">"
        else:
            result = result + " "
        i = i + 1
    result = result + "] " + c + "/" + t
    return result

def spinner_frames():
    return ["|", "/", "-", "\\"]

def dots(seq, max_dots=3):
    count = int(seq) % (max_dots + 1)
    result = ""
    i = 0
    while i < count:
        result = result + "."
        i = i + 1
    return result

def counter(current, total, prefix=""):
    c = str(int(current))
    t = str(int(total))
    cp = ""
    i = 0
    while i < len(t) - len(c):
        cp = cp + " "
        i = i + 1
    return prefix + cp + c + "/" + t

def eta(elapsed, current, total):
    if int(current) <= 0:
        return "--:--:--"
    rate = float(elapsed) / int(current)
    remaining = rate * (int(total) - int(current))
    if remaining < 60:
        return "0:" + _zp(int(remaining))
    if remaining < 3600:
        m = int(remaining) // 60
        s = int(remaining) % 60
        return str(m) + ":" + _zp(s)
    h = int(remaining) // 3600
    m = (int(remaining) % 3600) // 60
    s = int(remaining) % 60
    return str(h) + ":" + _zp(m) + ":" + _zp(s)

def _zp(n):
    if n < 10:
        return "0" + str(n)
    return str(n)
