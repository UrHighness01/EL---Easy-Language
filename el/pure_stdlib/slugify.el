# Pure EL Slugify Module
# URL-safe slug generation without Python FFI

_CHARS = "0123456789abcdefghijklmnopqrstuvwxyz"

def slugify(text, separator="-"):
    s = str(text)
    s = lower(s)
    result = ""
    i = 0
    while i < len(s):
        ch = s[i]
        if (ch >= "a" and ch <= "z") or (ch >= "0" and ch <= "9"):
            result = result + ch
        elif ch == " " or ch == "-" or ch == "_":
            if len(result) > 0 and result[-1] != separator:
                result = result + separator
        i = i + 1
    # Remove trailing separator
    while len(result) > 0 and result[-1] == separator:
        result = result[0:len(result)-1]
    # Remove leading separator
    while len(result) > 0 and result[0] == separator:
        result = result[1:]
    return result

def camel_to_slug(text):
    s = str(text)
    result = ""
    i = 0
    while i < len(s):
        ch = s[i]
        if ch >= "A" and ch <= "Z":
            if i > 0:
                result = result + "-"
            result = result + lower(ch)
        else:
            result = result + ch
        i = i + 1
    return result

def truncate_slug(text, max_len=50, separator="-"):
    slug = slugify(text, separator)
    if len(slug) <= max_len:
        return slug
    return slug[0:max_len].rstrip(separator)

# Module-level LCG state, seeded once from the clock - see base62.el's
# random() for why re-sampling time_now() per character is wrong.
_rng_state = int(time_now() * 1000000) ^ 0x9E3779B97F4A7C15

def _next_val():
    global _rng_state
    _rng_state = (_rng_state * 1103515245 + 12345) % 4294967296
    return (_rng_state >> 16) % 36

def random_slug(len=8):
    result = ""
    i = 0
    while i < int(len):
        result = result + _CHARS[_next_val()]
        i = i + 1
    return result
