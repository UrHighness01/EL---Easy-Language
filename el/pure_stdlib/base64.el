# Pure EL base64 encoding/decoding implementation
#
# Known divergence from Python's real base64 module: b64encode/b32encode/
# b16encode return a plain str (not bytes), and the *decode functions
# return a list of byte values (not bytes) - established, tested
# behavior across this file (see tests/test_pure_base64.py) that would
# take a wider breaking change to align with Python's bytes-returning
# API. Use b64encode_str/b64decode_str for the string round-trip.

def _as_ascii_str(data):
    # Real Python's decode functions accept either str or
    # bytes-like input (ASCII-encoded base64 alphabets are always
    # representable as plain ASCII either way); this module's own
    # tables are all keyed by str characters, so bytes input is
    # decoded to str once up front rather than needing every table
    # lookup site to handle both key types.
    if type(data) == "bytes" or type(data) == "bytearray":
        return data.decode("ascii")
    return data

def _map_lookup(char_map, ch, message):
    # Real binascii raises binascii.Error (a ValueError subclass) for a
    # character outside the alphabet; indexing the dict directly raised
    # a bare KeyError instead.
    if ch in char_map:
        return char_map[ch]
    raise ValueError(message)

def _get_base64_chars():
    return "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

def _get_base64_map():
    chars = _get_base64_chars()
    m = {}
    i = 0
    while i < len(chars):
        m[chars[i]] = i
        i = i + 1
    return m

def b64encode(data):
    if type(data) == "str":
        # Encode to real UTF-8 bytes, not one byte per Unicode codepoint -
        # a non-ASCII character (e.g. "é", codepoint 233) is more than one
        # UTF-8 byte, so ord(c) straight produces a value that doesn't
        # match base64 of the string's actual UTF-8 bytes anywhere else.
        data = list(data.encode("utf-8"))

    chars = _get_base64_chars()
    result = ""
    i = 0

    while i < len(data):
        b1 = data[i]
        b2 = 0
        b3 = 0

        if i + 1 < len(data):
            b2 = data[i + 1]
        if i + 2 < len(data):
            b3 = data[i + 2]

        idx1 = b1 // 4
        idx2 = ((b1 % 4) * 16) + (b2 // 16)
        idx3 = ((b2 % 16) * 4) + (b3 // 64)
        idx4 = b3 % 64

        result = result + chars[idx1]
        result = result + chars[idx2]

        if i + 1 < len(data):
            result = result + chars[idx3]
        else:
            result = result + "="

        if i + 2 < len(data):
            result = result + chars[idx4]
        else:
            result = result + "="

        i = i + 3

    return result

def b64decode(data):
    data = _as_ascii_str(data)
    if not data:
        return []

    if len(data) % 4 == 1:
        raise ValueError("Invalid base64-encoded string: number of data characters (" + str(len(data)) + ") cannot be 1 more than a multiple of 4")
    if len(data) % 4 != 0:
        raise ValueError("Incorrect padding")

    char_map = _get_base64_map()
    result = []
    i = 0

    while i < len(data):
        if data[i] == "=":
            break

        c1 = _map_lookup(char_map, data[i], "Only base64 data is allowed")
        c2 = 0
        c3 = 0
        c4 = 0

        if i + 1 < len(data) and data[i + 1] != "=":
            c2 = _map_lookup(char_map, data[i + 1], "Only base64 data is allowed")
        if i + 2 < len(data) and data[i + 2] != "=":
            c3 = _map_lookup(char_map, data[i + 2], "Only base64 data is allowed")
        if i + 3 < len(data) and data[i + 3] != "=":
            c4 = _map_lookup(char_map, data[i + 3], "Only base64 data is allowed")

        b1 = (c1 * 4) + (c2 // 16)
        result = append(result, b1)

        if i + 2 < len(data) and data[i + 2] != "=":
            b2 = ((c2 % 16) * 16) + (c3 // 4)
            result = append(result, b2)

        if i + 3 < len(data) and data[i + 3] != "=":
            b3 = ((c3 % 4) * 64) + c4
            result = append(result, b3)

        i = i + 4

    return result

def b64encode_str(s):
    return b64encode(s)

def b64decode_str(data):
    bytes_list = b64decode(data)
    return bytes(bytes_list).decode("utf-8")

def urlsafe_b64encode(data):
    # The "URL-safe" alphabet swaps the two characters that aren't
    # safe to put in a URL/filename as-is: '+' -> '-' and '/' -> '_'.
    return b64encode(data).replace("+", "-").replace("/", "_")

def urlsafe_b64decode(data):
    data = _as_ascii_str(data)
    return b64decode(data.replace("-", "+").replace("_", "/"))

def _get_base32_chars():
    return "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"

def _get_base32_map():
    chars = _get_base32_chars()
    m = {}
    i = 0
    while i < len(chars):
        m[chars[i]] = i
        i = i + 1
    return m

def b32encode(data):
    if type(data) == "str":
        data = list(data.encode("utf-8"))

    chars = _get_base32_chars()
    result = ""
    i = 0

    while i < len(data):
        b1 = data[i] if i < len(data) else 0
        b2 = data[i + 1] if i + 1 < len(data) else 0
        b3 = data[i + 2] if i + 2 < len(data) else 0
        b4 = data[i + 3] if i + 3 < len(data) else 0
        b5 = data[i + 4] if i + 4 < len(data) else 0

        idx1 = b1 // 8
        idx2 = ((b1 % 8) * 4) + (b2 // 64)
        idx3 = (b2 % 64) // 2
        idx4 = ((b2 % 2) * 16) + (b3 // 16)
        idx5 = ((b3 % 16) * 2) + (b4 // 128)
        idx6 = (b4 % 128) // 4
        idx7 = ((b4 % 4) * 8) + (b5 // 32)
        idx8 = b5 % 32

        result = result + chars[idx1]
        result = result + chars[idx2]

        if i + 1 < len(data):
            result = result + chars[idx3]
            result = result + chars[idx4]
        else:
            result = result + "======"
            i = i + 5
            continue

        if i + 2 < len(data):
            result = result + chars[idx5]
        else:
            result = result + "===="
            i = i + 5
            continue

        if i + 3 < len(data):
            result = result + chars[idx6]
            result = result + chars[idx7]
        else:
            result = result + "==="
            i = i + 5
            continue

        if i + 4 < len(data):
            result = result + chars[idx8]
        else:
            result = result + "="

        i = i + 5

    return result

def b32decode(data):
    data = _as_ascii_str(data)
    if not data:
        return []
    if len(data) % 8 != 0:
        raise ValueError("Incorrect padding")

    char_map = _get_base32_map()
    result = []
    i = 0

    while i < len(data):
        if data[i] == "=":
            break

        c1 = _map_lookup(char_map, data[i], "Non-base32 digit found") if i < len(data) and data[i] != "=" else 0
        c2 = _map_lookup(char_map, data[i + 1], "Non-base32 digit found") if i + 1 < len(data) and data[i + 1] != "=" else 0
        c3 = _map_lookup(char_map, data[i + 2], "Non-base32 digit found") if i + 2 < len(data) and data[i + 2] != "=" else 0
        c4 = _map_lookup(char_map, data[i + 3], "Non-base32 digit found") if i + 3 < len(data) and data[i + 3] != "=" else 0
        c5 = _map_lookup(char_map, data[i + 4], "Non-base32 digit found") if i + 4 < len(data) and data[i + 4] != "=" else 0
        c6 = _map_lookup(char_map, data[i + 5], "Non-base32 digit found") if i + 5 < len(data) and data[i + 5] != "=" else 0
        c7 = _map_lookup(char_map, data[i + 6], "Non-base32 digit found") if i + 6 < len(data) and data[i + 6] != "=" else 0
        c8 = _map_lookup(char_map, data[i + 7], "Non-base32 digit found") if i + 7 < len(data) and data[i + 7] != "=" else 0

        b1 = (c1 * 8) + (c2 // 4)
        result = append(result, b1)

        if i + 3 < len(data) and data[i + 3] != "=":
            b2 = ((c2 % 4) * 64) + (c3 * 2) + (c4 // 16)
            result = append(result, b2)

        if i + 4 < len(data) and data[i + 4] != "=":
            b3 = ((c4 % 16) * 16) + (c5 // 2)
            result = append(result, b3)

        if i + 6 < len(data) and data[i + 6] != "=":
            b4 = ((c5 % 2) * 128) + (c6 * 4) + (c7 // 8)
            result = append(result, b4)

        if i + 7 < len(data) and data[i + 7] != "=":
            b5 = ((c7 % 8) * 32) + c8
            result = append(result, b5)

        i = i + 8

    return result

def b16encode(data):
    if type(data) == "str":
        data = list(data.encode("utf-8"))

    hex_chars = "0123456789ABCDEF"
    result = ""
    i = 0
    while i < len(data):
        byte = data[i]
        result = result + hex_chars[byte // 16]
        result = result + hex_chars[byte % 16]
        i = i + 1
    return result

def b16decode(data):
    data = _as_ascii_str(data)
    if len(data) % 2 != 0:
        raise ValueError("Odd-length string")
    hex_map = {}
    hex_map["0"] = 0
    hex_map["1"] = 1
    hex_map["2"] = 2
    hex_map["3"] = 3
    hex_map["4"] = 4
    hex_map["5"] = 5
    hex_map["6"] = 6
    hex_map["7"] = 7
    hex_map["8"] = 8
    hex_map["9"] = 9
    hex_map["A"] = 10
    hex_map["B"] = 11
    hex_map["C"] = 12
    hex_map["D"] = 13
    hex_map["E"] = 14
    hex_map["F"] = 15
    hex_map["a"] = 10
    hex_map["b"] = 11
    hex_map["c"] = 12
    hex_map["d"] = 13
    hex_map["e"] = 14
    hex_map["f"] = 15

    result = []
    i = 0
    while i < len(data):
        if i + 1 < len(data):
            high = _map_lookup(hex_map, data[i], "Non-base16 digit found")
            low = _map_lookup(hex_map, data[i + 1], "Non-base16 digit found")
            result = append(result, high * 16 + low)
        i = i + 2
    return result

# ── base85 / ascii85 ──────────────────────────────────────────────────────
# Same conventions as the rest of this module: *encode returns a str,
# *decode returns a list of byte values (and accepts str or bytes input).

_B85_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~"

def _b85_decode_map():
    m = {}
    i = 0
    while i < len(_B85_ALPHABET):
        m[_B85_ALPHABET[i]] = i
        i = i + 1
    return m

def _b85_5chars(b0, b1, b2, b3):
    value = b0 * 16777216 + b1 * 65536 + b2 * 256 + b3
    d4 = value % 85
    value = value // 85
    d3 = value % 85
    value = value // 85
    d2 = value % 85
    value = value // 85
    d1 = value % 85
    d0 = value // 85
    return _B85_ALPHABET[d0] + _B85_ALPHABET[d1] + _B85_ALPHABET[d2] + _B85_ALPHABET[d3] + _B85_ALPHABET[d4]

def b85encode(data, pad=false):
    if type(data) == "str":
        data = list(data.encode("utf-8"))
    result = ""
    i = 0
    while i < len(data):
        n = len(data) - i
        if n > 4:
            n = 4
        b0 = data[i]
        b1 = 0
        b2 = 0
        b3 = 0
        if n > 1:
            b1 = data[i + 1]
        if n > 2:
            b2 = data[i + 2]
        if n > 3:
            b3 = data[i + 3]
        chunk = _b85_5chars(b0, b1, b2, b3)
        if n < 4 and not pad:
            chunk = chunk[0:n + 1]
        result = result + chunk
        i = i + 4
    return result

def b85decode(data):
    data = _as_ascii_str(data)
    m = _b85_decode_map()
    padding = (5 - (len(data) % 5)) % 5
    padded = data + ("~" * padding)
    result = []
    i = 0
    while i < len(padded):
        acc = 0
        j = 0
        while j < 5:
            c = padded[i + j]
            if c not in m:
                raise ValueError("bad base85 character at position " + str(i + j))
            acc = acc * 85 + m[c]
            j = j + 1
        if acc > 4294967295:
            raise ValueError("base85 overflow in hunk starting at byte " + str(i))
        result = append(result, (acc // 16777216) % 256)
        result = append(result, (acc // 65536) % 256)
        result = append(result, (acc // 256) % 256)
        result = append(result, acc % 256)
        i = i + 5
    if padding > 0:
        result = result[0:len(result) - padding]
    return result

def _a85_5chars(b0, b1, b2, b3, foldnuls, foldspaces):
    value = b0 * 16777216 + b1 * 65536 + b2 * 256 + b3
    if foldnuls and value == 0:
        return "z"
    if foldspaces and value == 538976288:  # 0x20202020
        return "y"
    d4 = value % 85
    value = value // 85
    d3 = value % 85
    value = value // 85
    d2 = value % 85
    value = value // 85
    d1 = value % 85
    d0 = value // 85
    return chr(d0 + 33) + chr(d1 + 33) + chr(d2 + 33) + chr(d3 + 33) + chr(d4 + 33)

def a85encode(data, foldspaces=false, wrapcol=0, pad=false, adobe=false):
    if type(data) == "str":
        data = list(data.encode("utf-8"))
    result = ""
    i = 0
    while i < len(data):
        n = len(data) - i
        if n > 4:
            n = 4
        b0 = data[i]
        b1 = 0
        b2 = 0
        b3 = 0
        if n > 1:
            b1 = data[i + 1]
        if n > 2:
            b2 = data[i + 2]
        if n > 3:
            b3 = data[i + 3]
        chunk = _a85_5chars(b0, b1, b2, b3, true, foldspaces)
        if n < 4 and not pad:
            if chunk == "z":
                chunk = "!!!!!"
            chunk = chunk[0:n + 1]
        result = result + chunk
        i = i + 4
    if adobe:
        result = "<~" + result
    if wrapcol != 0:
        if adobe and wrapcol < 2:
            wrapcol = 2
        chunks = []
        i = 0
        while i < len(result):
            end = i + wrapcol
            if end > len(result):
                end = len(result)
            chunks = append(chunks, result[i:end])
            i = end
        if adobe and len(chunks) > 0 and len(chunks[-1]) + 2 > wrapcol:
            chunks = append(chunks, "")
        result = "\n".join(chunks)
    if adobe:
        result = result + "~>"
    return result

def a85decode(data, foldspaces=false, adobe=false, ignorechars=" \t\n\r\v"):
    data = _as_ascii_str(data)
    if adobe:
        if not data.endswith("~>"):
            raise ValueError("Ascii85 encoded byte sequences must end with ~>")
        if data.startswith("<~"):
            data = data[2:len(data) - 2]
        else:
            data = data[0:len(data) - 2]
    result = []
    curr = []
    for c in data + "uuuu":
        o = ord(c)
        if o >= 33 and o <= 117:
            curr = append(curr, o - 33)
            if len(curr) == 5:
                acc = 0
                for d in curr:
                    acc = acc * 85 + d
                if acc > 4294967295:
                    raise ValueError("Ascii85 overflow")
                result = append(result, (acc // 16777216) % 256)
                result = append(result, (acc // 65536) % 256)
                result = append(result, (acc // 256) % 256)
                result = append(result, acc % 256)
                curr = []
        elif c == "z":
            if len(curr) > 0:
                raise ValueError("z inside Ascii85 5-tuple")
            result = append(result, 0)
            result = append(result, 0)
            result = append(result, 0)
            result = append(result, 0)
        elif foldspaces and c == "y":
            if len(curr) > 0:
                raise ValueError("y inside Ascii85 5-tuple")
            result = append(result, 32)
            result = append(result, 32)
            result = append(result, 32)
            result = append(result, 32)
        elif c in ignorechars:
            continue
        else:
            raise ValueError("Non-Ascii85 digit found: " + c)
    padding = 4 - len(curr)
    if padding > 0:
        result = result[0:len(result) - padding]
    return result
