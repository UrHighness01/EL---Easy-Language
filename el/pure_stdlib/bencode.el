# Pure EL Bencode Module
# BitTorrent bencode encoding/decoding without Python FFI

def _is_digit(ch):
    return ch >= "0" and ch <= "9"

def encode(obj):
    t = type(obj)
    if t == "int":
        return "i" + str(obj) + "e"
    if t == "str":
        return str(len(obj)) + ":" + obj
    if t == "list":
        result = "l"
        i = 0
        while i < len(obj):
            result = result + encode(obj[i])
            i = i + 1
        return result + "e"
    if t == "dict":
        # The bencode spec requires dictionary keys to appear sorted (as
        # raw byte strings) in the encoded output - this is canonical,
        # not cosmetic: real consumers (e.g. BitTorrent info-hash
        # computation) depend on it for byte-identical re-encoding.
        result = "d"
        sorted_keys = sorted(keys(obj))
        i = 0
        while i < len(sorted_keys):
            k = sorted_keys[i]
            result = result + encode(k) + encode(obj[k])
            i = i + 1
        return result + "e"
    return str(len(str(obj))) + ":" + str(obj)

def _decode_int(data, pos):
    pos = pos + 1
    end = pos
    while end < len(data) and data[end] != "e":
        end = end + 1
    n = int(data[pos:end])
    return [n, end + 1]

def _decode_str(data, pos):
    colon = pos
    while colon < len(data) and data[colon] != ":":
        colon = colon + 1
    length = int(data[pos:colon])
    start = colon + 1
    val = data[start:start + length]
    return [val, start + length]

def _decode_list(data, pos):
    pos = pos + 1
    result = []
    while pos < len(data) and data[pos] != "e":
        item = decode_at(data, pos)
        if item[0] == null:
            return [null, pos]
        result = append(result, item[0])
        pos = item[1]
    return [result, pos + 1]

def _decode_dict(data, pos):
    pos = pos + 1
    result = {}
    while pos < len(data) and data[pos] != "e":
        key = _decode_str(data, pos)
        if key[0] == null:
            return [null, pos]
        val = decode_at(data, key[1])
        if val[0] == null:
            return [null, pos]
        result[key[0]] = val[0]
        pos = val[1]
    return [result, pos + 1]

def decode_at(data, pos):
    if pos >= len(data):
        return [null, pos]
    ch = data[pos]
    if ch == "i":
        return _decode_int(data, pos)
    if _is_digit(ch):
        return _decode_str(data, pos)
    if ch == "l":
        return _decode_list(data, pos)
    if ch == "d":
        return _decode_dict(data, pos)
    return [null, pos]

def decode(data):
    result = decode_at(str(data), 0)
    return result[0]
