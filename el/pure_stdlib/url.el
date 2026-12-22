# Pure EL URL encoding/decoding implementation

def _should_encode(c, safe):
    if (c >= 'A' and c <= 'Z') or (c >= 'a' and c <= 'z') or (c >= '0' and c <= '9'):
        return false
    if c == '-' or c == '_' or c == '.' or c == '~':
        return false
    i = 0
    while i < len(safe):
        if c == safe[i]:
            return false
        i = i + 1
    return true

def _int_to_hex(n):
    hex_chars = "0123456789ABCDEF"
    if n == 0:
        return "0"
    result = ""
    while n > 0:
        result = hex_chars[n % 16] + result
        n = n // 16
    return result

def _hex_to_int(hex_str):
    hex_map = {}
    hex_map['0'] = 0
    hex_map['1'] = 1
    hex_map['2'] = 2
    hex_map['3'] = 3
    hex_map['4'] = 4
    hex_map['5'] = 5
    hex_map['6'] = 6
    hex_map['7'] = 7
    hex_map['8'] = 8
    hex_map['9'] = 9
    hex_map['A'] = 10
    hex_map['B'] = 11
    hex_map['C'] = 12
    hex_map['D'] = 13
    hex_map['E'] = 14
    hex_map['F'] = 15
    hex_map['a'] = 10
    hex_map['b'] = 11
    hex_map['c'] = 12
    hex_map['d'] = 13
    hex_map['e'] = 14
    hex_map['f'] = 15

    result = 0
    i = 0
    while i < len(hex_str):
        result = result * 16 + hex_map[hex_str[i]]
        i = i + 1
    return result

def url_encode(s, safe=""):
    # Percent-encode on UTF-8 bytes, not on Unicode codepoints directly -
    # a character outside ASCII (e.g. "ï", codepoint 239) is more than one
    # UTF-8 byte (0xC3 0xAF), so encoding ord(c) straight to one %XX byte
    # produces an invalid, non-roundtripping percent-encoding for any
    # non-ASCII text.
    result = ""
    i = 0
    while i < len(s):
        c = s[i]
        if _should_encode(c, safe):
            encoded_bytes = c.encode("utf-8")
            j = 0
            while j < len(encoded_bytes):
                byte_val = encoded_bytes[j]
                hex_str = _int_to_hex(byte_val)
                if len(hex_str) == 1:
                    hex_str = "0" + hex_str
                result = result + "%" + hex_str
                j = j + 1
        else:
            result = result + c
        i = i + 1
    return result

def url_decode(s):
    byte_values = []
    i = 0
    while i < len(s):
        if s[i] == '%' and i + 2 < len(s):
            hex_str = s[i+1:i+3]
            byte_values.append(_hex_to_int(hex_str))
            i = i + 3
        elif s[i] == '+':
            byte_values.append(32)  # space
            i = i + 1
        else:
            encoded = s[i].encode("utf-8")
            j = 0
            while j < len(encoded):
                byte_values.append(encoded[j])
                j = j + 1
            i = i + 1
    return bytes(byte_values).decode("utf-8")

def url_quote(s, safe="/"):
    return url_encode(s, safe)

def url_unquote(s):
    return url_decode(s)

def parse_qs(query_string):
    result = {}
    if not query_string:
        return result

    pairs = []
    current = ""
    i = 0
    while i < len(query_string):
        if query_string[i] == '&':
            if current:
                pairs = append(pairs, current)
            current = ""
        else:
            current = current + query_string[i]
        i = i + 1
    if current:
        pairs = append(pairs, current)

    i = 0
    while i < len(pairs):
        pair = pairs[i]
        eq_pos = -1
        j = 0
        while j < len(pair):
            if pair[j] == '=':
                eq_pos = j
                break
            j = j + 1

        if eq_pos >= 0:
            key = pair[0:eq_pos]
            value = pair[eq_pos+1:len(pair)]
            result[url_unquote(key)] = url_unquote(value)
        else:
            result[url_unquote(pair)] = ""
        i = i + 1

    return result

def urlencode(params):
    pairs = []
    for key in params:
        encoded_key = url_encode(str(key))
        encoded_val = url_encode(str(params[key]))
        pairs = append(pairs, encoded_key + "=" + encoded_val)

    result = ""
    i = 0
    while i < len(pairs):
        if i > 0:
            result = result + "&"
        result = result + pairs[i]
        i = i + 1
    return result
