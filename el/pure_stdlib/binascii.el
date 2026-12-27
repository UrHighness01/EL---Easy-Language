# Pure EL binascii - minimal drop-in for the parts of Python's binascii
# module that come up in practice (hexlify/unhexlify/b2a_hex/a2b_hex),
# built on EL's own native bytes.hex()/bytes.fromhex() rather than a
# reimplementation.

# EL can't subclass builtin exception types, so these are aliases
# rather than real Error/Incomplete subclasses - still catchable via
# the matching builtin (`except ValueError:`), which covers the
# common "except binascii.Error:" case since ValueError is what
# bytes.fromhex() itself already raises on malformed input.
Error = ValueError
Incomplete = ValueError

def hexlify(data, sep=null):
    raw = bytes(data).hex()
    if sep is not null:
        if type(sep) == "bytes":
            sep = sep.decode("ascii")
        parts = []
        i = 0
        while i < len(raw):
            parts = append(parts, raw[i:i+2])
            i = i + 2
        raw = sep.join(parts)
    return raw.encode("ascii")

def unhexlify(hexstr):
    if type(hexstr) == "bytes":
        hexstr = hexstr.decode("ascii")
    return bytes.fromhex(hexstr)

def b2a_hex(data, sep=null):
    return hexlify(data, sep)

def a2b_hex(hexstr):
    return unhexlify(hexstr)

def crc32(data, value=0):
    data = bytes(data)
    crc = value ^ 0xFFFFFFFF
    i = 0
    while i < len(data):
        crc = crc ^ data[i]
        j = 0
        while j < 8:
            mask = -(crc & 1)
            crc = (crc >> 1) ^ (0xEDB88320 & mask)
            j = j + 1
        i = i + 1
    return (crc ^ 0xFFFFFFFF) & 0xFFFFFFFF

def a2b_base64(data, strict_mode=false):
    import base64
    if type(data) == "bytes":
        data = data.decode("ascii")
    data = data.replace("\n", "").replace("\r", "")
    return bytes(base64.b64decode(data))

def b2a_base64(data, newline=true):
    import base64
    encoded = base64.b64encode(data)
    if type(encoded) == "bytes":
        encoded = encoded.decode("ascii")
    return (encoded + "\n").encode("ascii") if newline else encoded.encode("ascii")

__all__ = ['hexlify', 'unhexlify', 'b2a_hex', 'a2b_hex', 'crc32',
           'Error', 'Incomplete', 'a2b_base64', 'b2a_base64']
