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

def from_roman(s):
    text = s.upper()
    if not is_valid(text):
        return 0
    total = 0
    i = 0
    while i < len(_SYMBOLS):
        sym = _SYMBOLS[i]
        while text[0:len(sym)] == sym:
            total = total + _VALUES[i]
            text = text[len(sym):]
        i = i + 1
    return total

def is_valid(s):
    text = s.upper()
    if len(text) == 0:
        return false
    remaining = text
    i = 0
    while i < len(_SYMBOLS):
        sym = _SYMBOLS[i]
        while remaining[0:len(sym)] == sym:
            remaining = remaining[len(sym):]
        i = i + 1
    return len(remaining) == 0
