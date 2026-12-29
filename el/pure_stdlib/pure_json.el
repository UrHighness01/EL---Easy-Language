# Pure EL JSON module
# JSON parsing and encoding without Python dependencies

def skip_whitespace(s, pos):
    while pos < len(s):
        ch = s[pos]
        if ch == " " or ch == "\t" or ch == "\n" or ch == "\r":
            pos = pos + 1
        else:
            break
    return pos

def parse_string(s, pos):
    if pos >= len(s) or s[pos] != "\"":
        return [null, pos, "Expected quote"]

    pos = pos + 1
    result = ""

    while pos < len(s):
        ch = s[pos]

        if ch == "\"":
            return [result, pos + 1, null]
        elif ch == "\\":
            if pos + 1 >= len(s):
                return [null, pos, "Incomplete escape"]

            next_ch = s[pos + 1]
            if next_ch == "\"":
                result = result + "\""
            elif next_ch == "\\":
                result = result + "\\"
            elif next_ch == "/":
                result = result + "/"
            elif next_ch == "n":
                result = result + "\n"
            elif next_ch == "r":
                result = result + "\r"
            elif next_ch == "t":
                result = result + "\t"
            elif next_ch == "b":
                result = result + "\b"
            elif next_ch == "f":
                result = result + "\f"
            elif next_ch == "u":
                if pos + 6 > len(s):
                    return [null, pos, "Incomplete unicode escape"]
                hex4 = s[pos + 2:pos + 6]
                cp = int(hex4, 16)
                pos = pos + 6
                # A high surrogate followed immediately by a \u low
                # surrogate escape encodes one astral character (e.g.
                # emoji) across the pair, matching real Python's
                # json.loads - combine them instead of keeping each
                # lone surrogate as its own (unencodable) code point.
                if 0xd800 <= cp <= 0xdbff and pos + 6 <= len(s) and s[pos] == "\\" and s[pos + 1] == "u":
                    low_hex = s[pos + 2:pos + 6]
                    low = int(low_hex, 16)
                    if 0xdc00 <= low <= 0xdfff:
                        cp = 0x10000 + ((cp - 0xd800) << 10) + (low - 0xdc00)
                        pos = pos + 6
                result = result + chr(cp)
                continue
            else:
                result = result + next_ch

            pos = pos + 2
        elif ord(ch) < 0x20:
            # Strict JSON (and real Python's json.loads by default)
            # rejects a raw, unescaped control character inside a
            # string literal - it must appear as a \u00XX escape.
            return [null, pos, "Invalid control character"]
        else:
            result = result + ch
            pos = pos + 1

    return [null, pos, "Unterminated string"]

def parse_number(s, pos, parse_int=null, parse_float=null):
    start = pos

    if pos < len(s) and s[pos] == "-":
        pos = pos + 1

    if pos >= len(s):
        return [null, pos, "Invalid number"]

    if s[pos] == "0":
        pos = pos + 1
    else:
        if s[pos] < "0" or s[pos] > "9":
            return [null, pos, "Invalid number"]
        while pos < len(s) and s[pos] >= "0" and s[pos] <= "9":
            pos = pos + 1

    has_decimal = false
    if pos < len(s) and s[pos] == ".":
        has_decimal = true
        pos = pos + 1
        if pos >= len(s) or s[pos] < "0" or s[pos] > "9":
            return [null, pos, "Invalid decimal"]
        while pos < len(s) and s[pos] >= "0" and s[pos] <= "9":
            pos = pos + 1

    if pos < len(s):
        ch = s[pos]
        if ch == "e" or ch == "E":
            pos = pos + 1
            if pos < len(s):
                sign = s[pos]
                if sign == "+" or sign == "-":
                    pos = pos + 1
            if pos >= len(s) or s[pos] < "0" or s[pos] > "9":
                return [null, pos, "Invalid exponent"]
            while pos < len(s) and s[pos] >= "0" and s[pos] <= "9":
                pos = pos + 1

    num_str = s[start:pos]

    if has_decimal or "e" in num_str or "E" in num_str:
        if parse_float is not null:
            num = parse_float(num_str)
        else:
            num = float(num_str)
    else:
        if parse_int is not null:
            num = parse_int(num_str)
        else:
            num = int(num_str)

    return [num, pos, null]

def parse_value(s, pos, parse_int=null, parse_float=null):
    pos = skip_whitespace(s, pos)

    if pos >= len(s):
        return [null, pos, "Unexpected end"]

    ch = s[pos]

    if ch == "\"":
        return parse_string(s, pos)
    elif ch == "{":
        return parse_object(s, pos, parse_int, parse_float)
    elif ch == "[":
        return parse_array(s, pos, parse_int, parse_float)
    elif ch == "t":
        if pos + 4 <= len(s) and s[pos:pos + 4] == "true":
            return [true, pos + 4, null]
        return [null, pos, "Invalid literal"]
    elif ch == "f":
        if pos + 5 <= len(s) and s[pos:pos + 5] == "false":
            return [false, pos + 5, null]
        return [null, pos, "Invalid literal"]
    elif ch == "n":
        if pos + 4 <= len(s) and s[pos:pos + 4] == "null":
            return [null, pos + 4, null]
        return [null, pos, "Invalid literal"]
    elif ch == "N":
        # Real Python's json module accepts the non-standard NaN/
        # Infinity/-Infinity literals (its own dumps() emits them by
        # default too) even though they aren't valid JSON.
        if pos + 3 <= len(s) and s[pos:pos + 3] == "NaN":
            return [float("nan"), pos + 3, null]
        return [null, pos, "Invalid literal"]
    elif ch == "I":
        if pos + 8 <= len(s) and s[pos:pos + 8] == "Infinity":
            return [float("inf"), pos + 8, null]
        return [null, pos, "Invalid literal"]
    elif ch == "-" and pos + 9 <= len(s) and s[pos:pos + 9] == "-Infinity":
        return [float("-inf"), pos + 9, null]
    elif ch == "-" or (ch >= "0" and ch <= "9"):
        return parse_number(s, pos, parse_int, parse_float)
    else:
        return [null, pos, "Unexpected character"]

def parse_array(s, pos, parse_int=null, parse_float=null):
    if pos >= len(s) or s[pos] != "[":
        return [null, pos, "Expected ["]

    pos = pos + 1
    arr = []

    pos = skip_whitespace(s, pos)

    if pos < len(s) and s[pos] == "]":
        return [arr, pos + 1, null]

    while pos < len(s):
        result = parse_value(s, pos, parse_int, parse_float)
        value = result[0]
        pos = result[1]
        err = result[2]

        if err:
            return [null, pos, err]

        arr = append(arr, value)

        pos = skip_whitespace(s, pos)

        if pos >= len(s):
            return [null, pos, "Unexpected end in array"]

        if s[pos] == "]":
            return [arr, pos + 1, null]
        elif s[pos] == ",":
            pos = pos + 1
            pos = skip_whitespace(s, pos)
        else:
            return [null, pos, "Expected , or ]"]

    return [null, pos, "Unterminated array"]

def parse_object(s, pos, parse_int=null, parse_float=null):
    if pos >= len(s) or s[pos] != "{":
        return [null, pos, "Expected {"]

    pos = pos + 1
    obj = {}

    pos = skip_whitespace(s, pos)

    if pos < len(s) and s[pos] == "}":
        return [obj, pos + 1, null]

    while pos < len(s):
        pos = skip_whitespace(s, pos)

        if pos >= len(s):
            return [null, pos, "Unexpected end in object"]

        if s[pos] != "\"":
            return [null, pos, "Expected string key"]

        result = parse_string(s, pos)
        key = result[0]
        pos = result[1]
        err = result[2]

        if err:
            return [null, pos, err]

        pos = skip_whitespace(s, pos)

        if pos >= len(s) or s[pos] != ":":
            return [null, pos, "Expected :"]

        pos = pos + 1

        result = parse_value(s, pos, parse_int, parse_float)
        value = result[0]
        pos = result[1]
        err = result[2]

        if err:
            return [null, pos, err]

        obj[key] = value

        pos = skip_whitespace(s, pos)

        if pos >= len(s):
            return [null, pos, "Unexpected end in object"]

        if s[pos] == "}":
            return [obj, pos + 1, null]
        elif s[pos] == ",":
            pos = pos + 1
        else:
            return [null, pos, "Expected , or }"]

    return [null, pos, "Unterminated object"]

def loads(s, parse_int=null, parse_float=null):
    result = parse_value(s, 0, parse_int, parse_float)
    value = result[0]
    pos = result[1]
    err = result[2]

    if err:
        raise ValueError("JSON parse error: " + err)

    pos = skip_whitespace(s, pos)
    if pos < len(s):
        raise ValueError("Extra data after JSON")

    return value

def _key_str(k):
    # JSON object keys must be strings - real Python's json.dumps
    # coerces int/float/bool/None dict keys to their str() (e.g.
    # {1: "a"} -> {"1": "a"}) rather than raising.
    ktype = type(k)
    if ktype == "str":
        return k
    if ktype == "bool":
        return "true" if k else "false"
    if ktype == "NoneType":
        return "null"
    return str(k)

def _hex4(n):
    digits = "0123456789abcdef"
    return digits[(n >> 12) & 0xf] + digits[(n >> 8) & 0xf] + digits[(n >> 4) & 0xf] + digits[n & 0xf]

def escape_string(s, ensure_ascii=true):
    result = "\""
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\"":
            result = result + "\\\""
        elif ch == "\\":
            result = result + "\\\\"
        elif ch == "\n":
            result = result + "\\n"
        elif ch == "\r":
            result = result + "\\r"
        elif ch == "\t":
            result = result + "\\t"
        elif ch == "\b":
            result = result + "\\b"
        elif ch == "\f":
            result = result + "\\f"
        elif ord(ch) < 0x20:
            # The JSON spec requires every control character (U+0000-
            # U+001F) to be escaped, regardless of ensure_ascii - real
            # Python's json.dumps always emits \u00XX for these (not
            # just the handful with their own short escape above).
            result = result + "\\u" + _hex4(ord(ch))
        elif ensure_ascii and ord(ch) > 126:
            cp = ord(ch)
            if cp > 0xffff:
                # Encode as a UTF-16 surrogate pair, matching real
                # Python's json.dumps(ensure_ascii=True) output for
                # characters outside the Basic Multilingual Plane.
                cp = cp - 0x10000
                high = 0xd800 + (cp >> 10)
                low = 0xdc00 + (cp & 0x3ff)
                result = result + "\\u" + _hex4(high) + "\\u" + _hex4(low)
            else:
                result = result + "\\u" + _hex4(cp)
        else:
            result = result + ch
        i = i + 1
    result = result + "\""
    return result

def dumps_value(value, indent, current_indent, sort_keys=false, ensure_ascii=true):
    vtype = type(value)

    if vtype == "str":
        return escape_string(value, ensure_ascii)
    elif vtype == "int" or vtype == "float":
        if vtype == "float":
            if value != value:
                return "NaN"
            if value == float("inf"):
                return "Infinity"
            if value == float("-inf"):
                return "-Infinity"
        return str(value)
    elif vtype == "bool":
        if value:
            return "true"
        else:
            return "false"
    elif vtype == "NoneType":
        return "null"
    elif vtype == "list":
        if len(value) == 0:
            return "[]"

        if indent:
            result = "["
            i = 0
            while i < len(value):
                if i > 0:
                    result = result + ","
                result = result + "\n"
                j = 0
                while j < current_indent + indent:
                    result = result + " "
                    j = j + 1
                result = result + dumps_value(value[i], indent, current_indent + indent, sort_keys, ensure_ascii)
                i = i + 1
            result = result + "\n"
            j = 0
            while j < current_indent:
                result = result + " "
                j = j + 1
            result = result + "]"
            return result
        else:
            result = "["
            i = 0
            while i < len(value):
                if i > 0:
                    result = result + ","
                result = result + dumps_value(value[i], 0, 0, sort_keys, ensure_ascii)
                i = i + 1
            return result + "]"
    elif vtype == "dict":
        ks = keys(value)
        if sort_keys:
            ks = sorted(ks)
        if len(ks) == 0:
            return "{}"

        if indent:
            result = "{"
            i = 0
            while i < len(ks):
                key = ks[i]
                if i > 0:
                    result = result + ","
                result = result + "\n"
                j = 0
                while j < current_indent + indent:
                    result = result + " "
                    j = j + 1
                result = result + escape_string(_key_str(key), ensure_ascii) + ": "
                result = result + dumps_value(value[key], indent, current_indent + indent, sort_keys, ensure_ascii)
                i = i + 1
            result = result + "\n"
            j = 0
            while j < current_indent:
                result = result + " "
                j = j + 1
            result = result + "}"
            return result
        else:
            result = "{"
            i = 0
            while i < len(ks):
                key = ks[i]
                if i > 0:
                    result = result + ","
                result = result + escape_string(_key_str(key), ensure_ascii) + ":"
                result = result + dumps_value(value[key], 0, 0, sort_keys, ensure_ascii)
                i = i + 1
            return result + "}"
    else:
        raise TypeError("Cannot serialize type: " + vtype)

def dumps(value, indent, sort_keys=false, ensure_ascii=true):
    if not indent:
        indent = 0
    return dumps_value(value, indent, 0, sort_keys, ensure_ascii)

def dump(value, indent, sort_keys=false, ensure_ascii=true):
    return dumps(value, indent, sort_keys, ensure_ascii)

def load(s):
    return loads(s)
