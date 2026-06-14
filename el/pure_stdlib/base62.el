# Pure EL Base62 Module
# Base62 encoding/decoding (0-9, A-Z, a-z) without Python FFI

_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

def encode(n):
    num = int(n)
    if num == 0:
        return _CHARS[0]
    result = ""
    while num > 0:
        result = _CHARS[num % 62] + result
        num = num // 62
    return result

def decode(s):
    result = 0
    i = 0
    while i < len(s):
        ch = s[i]
        val = _find(ch)
        if val < 0:
            return 0
        result = result * 62 + val
        i = i + 1
    return result

def _find(ch):
    i = 0
    while i < 62:
        if _CHARS[i] == ch:
            return i
        i = i + 1
    return -1

def random(len):
    result = ""
    i = 0
    while i < int(len):
        r = int(time_now() * 1000000) % 62
        result = result + _CHARS[r]
        i = i + 1
    return result
