# Pure EL Unicode Module — basic unicode utilities

def is_ascii(s):
    i = 0
    while i < len(s):
        if ord(s[i]) > 127:
            return false
        i = i + 1
    return true

def is_printable(ch):
    c = ord(str(ch))
    return c >= 32 and c <= 126

def display_width(s):
    w = 0
    i = 0
    while i < len(s):
        c = ord(s[i])
        if c > 127:
            w = w + 2
        else:
            w = w + 1
        i = i + 1
    return w

def truncate(s, max_width):
    w = 0
    i = 0
    while i < len(s):
        c = ord(s[i])
        cw = 2 if c > 127 else 1
        if w + cw > max_width:
            return s[0:i]
        w = w + cw
        i = i + 1
    return s
