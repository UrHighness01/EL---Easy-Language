# Pure EL UUID Module
# UUID generation without Python FFI

def _hex(n):
    digits = "0123456789abcdef"
    result = ""
    while n > 0:
        result = digits[n % 16] + result
        n = n // 16
    if result == "":
        return "0"
    return result

# Module-level LCG state, seeded once from the clock. Unlike re-sampling
# time_now() on every digit (which produced highly correlated, non-random
# UUIDs when called in a tight loop at coarse clock resolution), this
# advances a proper pseudo-random recurrence across calls.
_rng_state = int(time_now() * 1000000) ^ 0x5DEECE66D

def _next_nibble():
    global _rng_state
    _rng_state = (_rng_state * 1103515245 + 12345) % 4294967296
    return (_rng_state >> 16) % 16

def _rand_hex(length):
    result = ""
    i = 0
    while i < length:
        result = result + _hex(_next_nibble())
        i = i + 1
    return result

def uuid4():
    # RFC 4122 variant: the first hex digit of the 4th group must be
    # one of 8/9/a/b (binary 10xx).
    variant_nibble = 8 + (_next_nibble() % 4)
    return (_rand_hex(8) + "-" + _rand_hex(4) + "-4" + _rand_hex(3) + "-" +
            _hex(variant_nibble) + _rand_hex(3) + "-" + _rand_hex(12))

def is_uuid(s):
    if len(s) != 36:
        return false
    if s[8] != "-" or s[13] != "-" or s[18] != "-" or s[23] != "-":
        return false
    return true
