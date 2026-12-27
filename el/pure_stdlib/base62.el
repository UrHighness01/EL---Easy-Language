# Pure EL Base62 Module
# Base62 encoding/decoding (0-9, A-Z, a-z) without Python FFI

_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

def encode(n):
    num = int(n)
    if num < 0:
        # Without this check, the while loop below (num > 0) never runs
        # for a negative num, silently returning "" instead of raising -
        # decode("") then returns 0, so a negative input round-trips to
        # the wrong value (0) with no error at either step.
        raise ValueError("base62.encode() does not support negative numbers")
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

# Module-level LCG state, seeded once from the clock. Re-sampling
# time_now() on every character inside a tight loop produced highly
# correlated output (verified: ~24% consecutive-position character
# match rate across calls vs. the ~1.6% expected from true randomness,
# plus frequent collisions), so this advances a proper recurrence
# across calls instead.
_rng_state = int(time_now() * 1000000) ^ 0x2545F4914F6CDD1D

def _next_val():
    global _rng_state
    _rng_state = (_rng_state * 1103515245 + 12345) % 4294967296
    return (_rng_state >> 16) % 62

def random(len):
    result = ""
    i = 0
    while i < int(len):
        result = result + _CHARS[_next_val()]
        i = i + 1
    return result
