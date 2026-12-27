# Pure EL Roman Numerals Module
# Convert between integers (1-3999) and Roman numeral strings, no Python FFI

_VALUES = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1]
_SYMBOLS = ["M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"]

def to_roman(n):
    num = int(n)
    if num < 1 or num > 3999:
        return ""
    result = ""
    i = 0
    while i < len(_VALUES):
        while num >= _VALUES[i]:
            result = result + _SYMBOLS[i]
            num = num - _VALUES[i]
        i = i + 1
    return result

def _decode_raw(text):
    # Greedily decompose a Roman numeral string into its numeric value,
    # without checking canonical form. Returns [value, leftover] where
    # leftover is any unconsumed suffix (non-empty means malformed input).
    total = 0
    remaining = text
    i = 0
    while i < len(_SYMBOLS):
        sym = _SYMBOLS[i]
        while remaining[0:len(sym)] == sym:
            total = total + _VALUES[i]
            remaining = remaining[len(sym):]
        i = i + 1
    return [total, remaining]

def from_roman(s):
    text = s.upper()
    if not is_valid(text):
        return 0
    decoded = _decode_raw(text)
    return decoded[0]

def is_valid(s):
    text = s.upper()
    if len(text) == 0:
        return false
    decoded = _decode_raw(text)
    if len(decoded[1]) != 0:
        return false
    value = decoded[0]
    if value < 1 or value > 3999:
        return false
    # Reject non-canonical forms (e.g. "IIII", "VV", "IM") by checking
    # that re-encoding the decoded value reproduces the exact input -
    # real Roman numerals have exactly one canonical spelling per value.
    return to_roman(value) == text
