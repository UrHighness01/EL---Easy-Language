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

    char_map = _get_base64_map()
    result = []
    i = 0

    while i < len(data):
        if data[i] == "=":
            break

        c1 = char_map[data[i]]
        c2 = 0
        c3 = 0
        c4 = 0

        if i + 1 < len(data) and data[i + 1] != "=":
            c2 = char_map[data[i + 1]]
        if i + 2 < len(data) and data[i + 2] != "=":
            c3 = char_map[data[i + 2]]
        if i + 3 < len(data) and data[i + 3] != "=":
            c4 = char_map[data[i + 3]]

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

    char_map = _get_base32_map()
    result = []
    i = 0

    while i < len(data):
        if data[i] == "=":
            break

        c1 = char_map[data[i]] if i < len(data) and data[i] != "=" else 0
        c2 = char_map[data[i + 1]] if i + 1 < len(data) and data[i + 1] != "=" else 0
        c3 = char_map[data[i + 2]] if i + 2 < len(data) and data[i + 2] != "=" else 0
        c4 = char_map[data[i + 3]] if i + 3 < len(data) and data[i + 3] != "=" else 0
        c5 = char_map[data[i + 4]] if i + 4 < len(data) and data[i + 4] != "=" else 0
        c6 = char_map[data[i + 5]] if i + 5 < len(data) and data[i + 5] != "=" else 0
        c7 = char_map[data[i + 6]] if i + 6 < len(data) and data[i + 6] != "=" else 0
        c8 = char_map[data[i + 7]] if i + 7 < len(data) and data[i + 7] != "=" else 0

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
            high = hex_map[data[i]]
            low = hex_map[data[i + 1]]
            result = append(result, high * 16 + low)
        i = i + 2
    return result
