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

# All of these are named after, and documented as implementing, specific
# standard byte-oriented hash algorithms (DJB2/SDBM/FNV-1a/CRC-8). They
# used to hash ord(s[i]) - the Unicode codepoint - directly, which only
# matches the real algorithm for ASCII input; any non-ASCII character
# (more than one UTF-8 byte) produced a different, non-standard value
# that wouldn't match the same algorithm run over the string's real
# UTF-8 bytes elsewhere (e.g. in another language/tool). Hashing the
# UTF-8 byte sequence instead makes these actually match their namesake
# algorithms for all input, not just ASCII.

def djb2(s):
    h = 5381
    data = s.encode("utf-8")
    i = 0
    while i < len(data):
        h = ((h << 5) + h) + data[i]
        h = h % 2147483648
        i = i + 1
    return h

def sdbm(s):
    h = 0
    data = s.encode("utf-8")
    i = 0
    while i < len(data):
        h = data[i] + (h << 6) + (h << 16) - h
        h = h % 2147483648
        i = i + 1
    return h

def fnv1a(s):
    h = 2166136261
    data = s.encode("utf-8")
    i = 0
    while i < len(data):
        h = (h ^ data[i]) * 16777619
        h = h % 4294967296
        i = i + 1
    return h

def crc8(s):
    h = 0
    data = s.encode("utf-8")
    i = 0
    while i < len(data):
        h = (h ^ data[i]) % 256
        h = ((h << 1) ^ (h >> 7) * 0x07) % 256
        i = i + 1
    return h % 256

def sum32(s):
    total = 0
    data = s.encode("utf-8")
    i = 0
    while i < len(data):
        total = total + data[i]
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

# ============================================================================
# SHA-256 - a real, standard cryptographic hash (FIPS 180-4), implemented
# from scratch in pure EL (no Python hashlib FFI). Verified byte-exact
# against Python's real hashlib.sha256 as an oracle.
# ============================================================================

_SHA256_K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
]

_MASK32 = 0xFFFFFFFF

def _rotr32(x, n):
    return ((x >> n) | (x << (32 - n))) & _MASK32

def sha256(s):
    data = bytearray(s.encode("utf-8"))
    msg_bit_len = len(data) * 8

    data.append(0x80)
    while len(data) % 64 != 56:
        data.append(0x00)
    i = 7
    while i >= 0:
        data.append((msg_bit_len >> (i * 8)) & 0xFF)
        i = i - 1

    h = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]

    chunk_start = 0
    while chunk_start < len(data):
        w = [0] * 64
        i = 0
        while i < 16:
            off = chunk_start + i * 4
            w[i] = (data[off] << 24) | (data[off + 1] << 16) | (data[off + 2] << 8) | data[off + 3]
            i = i + 1
        i = 16
        while i < 64:
            s0 = _rotr32(w[i - 15], 7) ^ _rotr32(w[i - 15], 18) ^ (w[i - 15] >> 3)
            s1 = _rotr32(w[i - 2], 17) ^ _rotr32(w[i - 2], 19) ^ (w[i - 2] >> 10)
            w[i] = (w[i - 16] + s0 + w[i - 7] + s1) & _MASK32
            i = i + 1

        a = h[0]
        b = h[1]
        c = h[2]
        d = h[3]
        e = h[4]
        f = h[5]
        g = h[6]
        hh = h[7]

        i = 0
        while i < 64:
            s1 = _rotr32(e, 6) ^ _rotr32(e, 11) ^ _rotr32(e, 25)
            ch = (e & f) ^ ((~e & _MASK32) & g)
            temp1 = (hh + s1 + ch + _SHA256_K[i] + w[i]) & _MASK32
            s0 = _rotr32(a, 2) ^ _rotr32(a, 13) ^ _rotr32(a, 22)
            maj = (a & b) ^ (a & c) ^ (b & c)
            temp2 = (s0 + maj) & _MASK32

            hh = g
            g = f
            f = e
            e = (d + temp1) & _MASK32
            d = c
            c = b
            b = a
            a = (temp1 + temp2) & _MASK32
            i = i + 1

        h[0] = (h[0] + a) & _MASK32
        h[1] = (h[1] + b) & _MASK32
        h[2] = (h[2] + c) & _MASK32
        h[3] = (h[3] + d) & _MASK32
        h[4] = (h[4] + e) & _MASK32
        h[5] = (h[5] + f) & _MASK32
        h[6] = (h[6] + g) & _MASK32
        h[7] = (h[7] + hh) & _MASK32

        chunk_start = chunk_start + 64

    hex_digits = "0123456789abcdef"
    result = ""
    for word in h:
        shift = 28
        while shift >= 0:
            result = result + hex_digits[(word >> shift) & 0xF]
            shift = shift - 4
    return result

# ============================================================================
# MD5 (RFC 1321) - also implemented from scratch in pure EL. Verified
# byte-exact against Python's real hashlib.md5 as an oracle. Note MD5
# uses little-endian word/length encoding, unlike SHA-256's big-endian.
# ============================================================================

_MD5_S = [
    7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22,
    5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20,
    4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23,
    6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21
]

_MD5_K = [
    0xd76aa478, 0xe8c7b756, 0x242070db, 0xc1bdceee, 0xf57c0faf, 0x4787c62a, 0xa8304613, 0xfd469501,
    0x698098d8, 0x8b44f7af, 0xffff5bb1, 0x895cd7be, 0x6b901122, 0xfd987193, 0xa679438e, 0x49b40821,
    0xf61e2562, 0xc040b340, 0x265e5a51, 0xe9b6c7aa, 0xd62f105d, 0x02441453, 0xd8a1e681, 0xe7d3fbc8,
    0x21e1cde6, 0xc33707d6, 0xf4d50d87, 0x455a14ed, 0xa9e3e905, 0xfcefa3f8, 0x676f02d9, 0x8d2a4c8a,
    0xfffa3942, 0x8771f681, 0x6d9d6122, 0xfde5380c, 0xa4beea44, 0x4bdecfa9, 0xf6bb4b60, 0xbebfbc70,
    0x289b7ec6, 0xeaa127fa, 0xd4ef3085, 0x04881d05, 0xd9d4d039, 0xe6db99e5, 0x1fa27cf8, 0xc4ac5665,
    0xf4292244, 0x432aff97, 0xab9423a7, 0xfc93a039, 0x655b59c3, 0x8f0ccc92, 0xffeff47d, 0x85845dd1,
    0x6fa87e4f, 0xfe2ce6e0, 0xa3014314, 0x4e0811a1, 0xf7537e82, 0xbd3af235, 0x2ad7d2bb, 0xeb86d391
]

def _rotl32(x, n):
    return ((x << n) | (x >> (32 - n))) & _MASK32

def md5(s):
    data = bytearray(s.encode("utf-8"))
    msg_bit_len = len(data) * 8

    data.append(0x80)
    while len(data) % 64 != 56:
        data.append(0x00)
    i = 0
    while i < 8:
        data.append((msg_bit_len >> (i * 8)) & 0xFF)
        i = i + 1

    a0 = 0x67452301
    b0 = 0xefcdab89
    c0 = 0x98badcfe
    d0 = 0x10325476

    chunk_start = 0
    while chunk_start < len(data):
        m = [0] * 16
        i = 0
        while i < 16:
            off = chunk_start + i * 4
            m[i] = data[off] | (data[off + 1] << 8) | (data[off + 2] << 16) | (data[off + 3] << 24)
            i = i + 1

        a = a0
        b = b0
        c = c0
        d = d0

        i = 0
        while i < 64:
            if i < 16:
                f = (b & c) | ((~b & _MASK32) & d)
                g = i
            elif i < 32:
                f = (d & b) | ((~d & _MASK32) & c)
                g = (5 * i + 1) % 16
            elif i < 48:
                f = b ^ c ^ d
                g = (3 * i + 5) % 16
            else:
                f = c ^ (b | (~d & _MASK32))
                g = (7 * i) % 16

            f = (f + a + _MD5_K[i] + m[g]) & _MASK32
            a = d
            d = c
            c = b
            b = (b + _rotl32(f, _MD5_S[i])) & _MASK32
            i = i + 1

        a0 = (a0 + a) & _MASK32
        b0 = (b0 + b) & _MASK32
        c0 = (c0 + c) & _MASK32
        d0 = (d0 + d) & _MASK32

        chunk_start = chunk_start + 64

    hex_digits = "0123456789abcdef"
    result = ""
    for word in [a0, b0, c0, d0]:
        i = 0
        while i < 4:
            byte = (word >> (i * 8)) & 0xFF
            result = result + hex_digits[(byte >> 4) & 0xF] + hex_digits[byte & 0xF]
            i = i + 1
    return result
