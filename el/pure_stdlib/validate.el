# Pure EL Validator Module
# Input validation utilities without Python FFI
#
# API:
#   validate.is_email(s) -> bool
#   validate.is_url(s) -> bool
#   validate.is_ipv4(s) -> bool
#   validate.is_hex_color(s) -> bool
#   validate.is_alpha(s) -> bool
#   validate.is_alphanumeric(s) -> bool
#   validate.is_digit(s) -> bool
#   validate.length(s, min, max) -> bool
#   validate.in_range(n, lo, hi) -> bool
#   validate.matches(s, pattern) -> bool

def is_digit(s):
    if s == "":
        return false
    i = 0
    while i < len(s):
        if s[i] < "0" or s[i] > "9":
            return false
        i = i + 1
    return true

def is_alpha(s):
    if s == "":
        return false
    i = 0
    while i < len(s):
        c = s[i]
        if not ((c >= "a" and c <= "z") or (c >= "A" and c <= "Z")):
            return false
        i = i + 1
    return true

def is_alphanumeric(s):
    if s == "":
        return false
    i = 0
    while i < len(s):
        c = s[i]
        if not ((c >= "a" and c <= "z") or (c >= "A" and c <= "Z") or (c >= "0" and c <= "9")):
            return false
        i = i + 1
    return true

def length(s, min_len, max_len):
    l = len(str(s))
    return l >= int(min_len) and l <= int(max_len)

def in_range(n, lo, hi):
    num = int(n)
    return num >= int(lo) and num <= int(hi)

def matches(s, pattern):
    # Simple glob-style pattern matching (* and ?)
    p = str(pattern)
    t = str(s)
    pi = 0
    ti = 0
    while pi < len(p) and ti < len(t):
        if p[pi] == "*":
            if pi == len(p) - 1:
                return true
            while ti < len(t):
                if _match_rest(p, pi + 1, t, ti):
                    return true
                ti = ti + 1
            return false
        elif p[pi] == "?":
            ti = ti + 1
            pi = pi + 1
        elif p[pi] == t[ti]:
            ti = ti + 1
            pi = pi + 1
        else:
            return false
    while pi < len(p) and p[pi] == "*":
        pi = pi + 1
    return pi == len(p) and ti == len(t)

def _match_rest(p, pi, t, ti):
    while pi < len(p) and ti < len(t):
        if p[pi] == "*":
            return matches(t[ti:], p[pi:])
        elif p[pi] == "?":
            ti = ti + 1
            pi = pi + 1
        elif p[pi] == t[ti]:
            ti = ti + 1
            pi = pi + 1
        else:
            return false
    while pi < len(p) and p[pi] == "*":
        pi = pi + 1
    return pi == len(p) and ti == len(t)

def is_email(s):
    at = find(s, "@")
    if at <= 0:
        return false
    local = s[0:at]
    domain = s[at + 1:]
    if len(local) == 0 or len(domain) == 0:
        return false
    dot = find(domain, ".")
    if dot <= 0:
        return false
    if dot == len(domain) - 1:
        return false
    return true

def is_url(s):
    if s[0:7] == "http://":
        return len(s) > 7
    if s[0:8] == "https://":
        return len(s) > 8
    return false

def is_ipv4(s):
    parts = split(s, ".")
    if len(parts) != 4:
        return false
    i = 0
    while i < 4:
        if not is_digit(parts[i]):
            return false
        n = int(parts[i])
        if n < 0 or n > 255:
            return false
        i = i + 1
    return true

def is_hex_color(s):
    if len(s) != 7:
        return false
    if s[0] != "#":
        return false
    i = 1
    while i < 7:
        c = s[i]
        if not ((c >= "0" and c <= "9") or (c >= "a" and c <= "f") or (c >= "A" and c <= "F")):
            return false
        i = i + 1
    return true
