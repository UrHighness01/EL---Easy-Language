# Pure EL Hash Module
# Simple hash/checksum functions without Python FFI
#
# API:
#   hash.djb2(s) -> int - DJB2 hash (simple string hash)
#   hash.sdbm(s) -> int - SDBM hash
#   hash.fnv1a(s) -> int - FNV-1a hash
#   hash.crc8(s) -> int - Simple CRC-8
#   hash.sum32(s) -> int - Simple additive checksum
#   hash.hex(n) -> string - Convert int to hex string
#   hash.hash_str(s) -> string - DJB2 hash as hex string

def djb2(s):
    h = 5381
    i = 0
    while i < len(s):
        h = ((h << 5) + h) + ord(s[i])
        h = h % 2147483648
        i = i + 1
    return h

def sdbm(s):
    h = 0
    i = 0
    while i < len(s):
        h = ord(s[i]) + (h << 6) + (h << 16) - h
        h = h % 2147483648
        i = i + 1
    return h

def fnv1a(s):
    h = 2166136261
    i = 0
    while i < len(s):
        h = (h ^ ord(s[i])) * 16777619
        h = h % 4294967296
        i = i + 1
    return h

def crc8(s):
    h = 0
    i = 0
    while i < len(s):
        h = (h ^ ord(s[i])) % 256
        h = ((h << 1) ^ (h >> 7) * 0x07) % 256
        i = i + 1
    return h % 256

def sum32(s):
    total = 0
    i = 0
    while i < len(s):
        total = total + ord(s[i])
        i = i + 1
    return total % 4294967296

def hex(n):
    digits = "0123456789abcdef"
    num = int(n)
    if num == 0:
        return "0"
    result = ""
    while num > 0:
        result = digits[num % 16] + result
        num = num // 16
    return result

def hash_str(s):
    return hex(djb2(s))
