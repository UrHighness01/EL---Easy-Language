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

def _rand_hex(len):
    result = ""
    i = 0
    while i < len:
        n = int(time_now() * 1000000) % 16
        result = result + _hex(n)
        i = i + 1
    return result

def uuid4():
    return _rand_hex(8) + "-" + _rand_hex(4) + "-4" + _rand_hex(3) + "-" + _rand_hex(4) + "-" + _rand_hex(12)

def is_uuid(s):
    if len(s) != 36:
        return false
    if s[8] != "-" or s[13] != "-" or s[18] != "-" or s[23] != "-":
        return false
    return true
