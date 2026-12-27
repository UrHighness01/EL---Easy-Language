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

_builtin_bytes = bytes

class UUID:
    # Minimal wrapper for an already-formed UUID string (e.g.
    # uuid.UUID("12345678-...")), exposing .hex/.int the way real
    # Python's uuid.UUID does - uuid4()/uuid3()/uuid5() themselves
    # still return a plain str (established, tested behavior that
    # existing code indexes/len()s directly), so this is purely an
    # additive constructor for parsing an existing UUID string.
    def __init__(uuid_str):
        s = str(uuid_str)
        if not is_uuid(s):
            raise ValueError("badly formed hexadecimal UUID string")
        self._str = s

    @property
    def hex():
        return self._str.replace("-", "")

    @property
    def int():
        # Can't call the builtin int(...) here - a known EL limitation
        # makes a class body's own method names (like this property's
        # own "int") shadow same-named outer globals inside every
        # method of the class, not just this one, so int(...) would
        # recurse into this property instead of the builtin.
        digits = "0123456789abcdef"
        result = 0
        for ch in self.hex:
            result = result * 16 + digits.index(ch)
        return result

    @property
    def bytes():
        # Can't call the builtin int(...) here either, for the same
        # class-body name-shadowing reason as the `int` property above.
        digits = "0123456789abcdef"
        h = self.hex
        out = bytearray()
        i = 0
        while i < len(h):
            out.append(digits.index(h[i]) * 16 + digits.index(h[i + 1]))
            i = i + 2
        return _builtin_bytes(out)

    @property
    def version():
        digits = "0123456789abcdef"
        return digits.index(self._str[14])

    def __str__():
        return self._str

    def __repr__():
        return "UUID('" + self._str + "')"

    def __eq__(other):
        if isinstance(other, UUID):
            return self._str == other._str
        if isinstance(other, str):
            return self._str == other
        return NotImplemented

    def __hash__():
        return hash(self._str)

    def __lt__(other):
        if isinstance(other, UUID):
            return self.int < other.int
        return NotImplemented

    def __le__(other):
        if isinstance(other, UUID):
            return self.int <= other.int
        return NotImplemented

    def __gt__(other):
        if isinstance(other, UUID):
            return self.int > other.int
        return NotImplemented

    def __ge__(other):
        if isinstance(other, UUID):
            return self.int >= other.int
        return NotImplemented

import hashlib

NIL = UUID("00000000-0000-0000-0000-000000000000")
MAX = UUID("ffffffff-ffff-ffff-ffff-ffffffffffff")

_fake_node = [null]

def getnode():
    # No pure-EL way to read the real hardware MAC address, so this
    # always takes real Python's own "can't get the real MAC" fallback
    # path: a random 48-bit number with its multicast bit set (RFC
    # 4122 4.5), generated once and cached for the process - matching
    # real Python's getnode()'s _random_getnode() behavior when the
    # true hardware address is unavailable.
    if _fake_node[0] is null:
        import random
        node = random.getrandbits(48) | (1 << 40)
        _fake_node[0] = node
    return _fake_node[0]

NAMESPACE_DNS = "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
NAMESPACE_URL = "6ba7b811-9dad-11d1-80b4-00c04fd430c8"
NAMESPACE_OID = "6ba7b812-9dad-11d1-80b4-00c04fd430c8"
NAMESPACE_X500 = "6ba7b814-9dad-11d1-80b4-00c04fd430c8"

def _format_hex32(hexdigits, version):
    # Set the 4-bit version (RFC 4122 S4.1.3) and the 2-bit variant
    # (S4.1.1, 10xx) on the raw 32 hex-digit digest, then punctuate.
    h = list(hexdigits[:32])
    h[12] = _hex(version)
    variant_nibble = 8 + (int(h[16], 16) % 4)
    h[16] = _hex(variant_nibble)
    h = "".join(h)
    return h[0:8] + "-" + h[8:12] + "-" + h[12:16] + "-" + h[16:20] + "-" + h[20:32]

def _namespace_uuid(namespace, name, version):
    ns_bytes = bytes.fromhex(replace(namespace, "-", ""))
    name_bytes = name.encode() if type(name) == "str" else name
    digest = hashlib.md5(ns_bytes + name_bytes) if version == 3 else hashlib.sha1(ns_bytes + name_bytes)
    return _format_hex32(digest, version)

def uuid3(namespace, name):
    """Namespace+name-based UUID (MD5), matching Python's uuid.uuid3."""
    return _namespace_uuid(namespace, name, 3)

def uuid5(namespace, name):
    """Namespace+name-based UUID (SHA-1), matching Python's uuid.uuid5."""
    return _namespace_uuid(namespace, name, 5)
