# Pure EL TOML module
# Simple TOML parsing (basic subset)

def is_whitespace(ch):
    return ch == " " or ch == "\t"

def skip_ws(s, pos):
    while pos < len(s) and is_whitespace(s[pos]):
        pos = pos + 1
    return pos

def parse_toml_string(s, pos):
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
            if next_ch == "n":
                result = result + "\n"
            elif next_ch == "t":
                result = result + "\t"
            elif next_ch == "\"":
                result = result + "\""
            elif next_ch == "\\":
                result = result + "\\"
            else:
                result = result + next_ch
            pos = pos + 2
        else:
            result = result + ch
            pos = pos + 1

    return [null, pos, "Unterminated string"]

def parse_toml_value(s, pos):
    pos = skip_ws(s, pos)

    if pos >= len(s):
        return [null, pos, "Unexpected end"]

    ch = s[pos]

    if ch == "\"":
        return parse_toml_string(s, pos)
    elif ch == "t":
        if pos + 4 <= len(s) and s[pos:pos + 4] == "true":
            return [true, pos + 4, null]
        return [null, pos, "Invalid literal"]
    elif ch == "f":
        if pos + 5 <= len(s) and s[pos:pos + 5] == "false":
            return [false, pos + 5, null]
        return [null, pos, "Invalid literal"]
    elif ch == "[":
        return parse_toml_array(s, pos)
    elif ch == "-" or (ch >= "0" and ch <= "9"):
        return parse_toml_number(s, pos)
    else:
        start = pos
        while pos < len(s):
            ch = s[pos]
            if ch == "\n" or ch == "\r" or ch == "#":
                break
            pos = pos + 1

        value_str = strip(s[start:pos])
        return [value_str, pos, null]

def parse_toml_number(s, pos):
    start = pos

    if s[pos] == "-":
        pos = pos + 1

    while pos < len(s) and s[pos] >= "0" and s[pos] <= "9":
        pos = pos + 1

    has_decimal = false
    if pos < len(s) and s[pos] == ".":
        has_decimal = true
        pos = pos + 1
        while pos < len(s) and s[pos] >= "0" and s[pos] <= "9":
            pos = pos + 1

    num_str = s[start:pos]

    if has_decimal:
        return [float(num_str), pos, null]
    else:
        return [int(num_str), pos, null]

def parse_toml_array(s, pos):
    if s[pos] != "[":
        return [null, pos, "Expected ["]

    pos = pos + 1
    arr = []

    while pos < len(s):
        pos = skip_ws(s, pos)

        if pos >= len(s):
            return [null, pos, "Unterminated array"]

        if s[pos] == "]":
            return [arr, pos + 1, null]

        if s[pos] == "\n" or s[pos] == "\r":
            pos = pos + 1
            continue

        if s[pos] == ",":
            pos = pos + 1
            continue

        result = parse_toml_value(s, pos)
        value = result[0]
        pos = result[1]
        err = result[2]

        if err:
            return [null, pos, err]

        arr = append(arr, value)

    return [null, pos, "Unterminated array"]

def loads(toml_str):
    lines = splitlines(toml_str)
    root = {}
    current_section = root
    section_name = ""

    i = 0
    while i < len(lines):
        line = lines[i]
        trimmed = strip(line)

        if len(trimmed) == 0 or trimmed[0] == "#":
            i = i + 1
            continue

        if trimmed[0] == "[":
            end_bracket = find(trimmed, "]")
            if end_bracket == -1:
                error("Invalid section header")

            section_name = strip(trimmed[1:end_bracket])

            # A table header may be dotted (e.g. [a.b.c]), which means a
            # chain of nested tables, not a single table literally named
            # "a.b.c" - navigate/create each level.
            parts = split(section_name, ".")
            node = root
            j = 0
            while j < len(parts):
                part = strip(parts[j])
                if part not in keys(node):
                    node[part] = {}
                node = node[part]
                j = j + 1
            current_section = node

        elif "=" in trimmed:
            eq_pos = find(trimmed, "=")
            key = strip(trimmed[0:eq_pos])
            value_str = strip(trimmed[eq_pos + 1:])

            result = parse_toml_value(value_str, 0)
            value = result[0]
            err = result[2]

            if err:
                error("Parse error: " + err)

            current_section[key] = value

        i = i + 1

    if len(keys(root)) == 1 and "" in keys(root):
        return root[""]

    return root

def dumps_value(value):
    vtype = type(value)

    if vtype == "str":
        escaped = ""
        i = 0
        while i < len(value):
            ch = value[i]
            if ch == "\\":
                escaped = escaped + "\\\\"
            elif ch == "\"":
                escaped = escaped + "\\\""
            elif ch == "\n":
                escaped = escaped + "\\n"
            elif ch == "\t":
                escaped = escaped + "\\t"
            else:
                escaped = escaped + ch
            i = i + 1
        return "\"" + escaped + "\""
    elif vtype == "int" or vtype == "float":
        return str(value)
    elif vtype == "bool":
        if value:
            return "true"
        else:
            return "false"
    elif vtype == "list":
        result = "["
        i = 0
        while i < len(value):
            if i > 0:
                result = result + ", "
            result = result + dumps_value(value[i])
            i = i + 1
        return result + "]"
    else:
        return str(value)

def dumps(data):
    vtype = type(data)

    if vtype != "dict":
        error("TOML root must be a dict")

    result = ""
    ks = keys(data)

    simple_keys = []
    section_keys = []

    i = 0
    while i < len(ks):
        key = ks[i]
        if type(data[key]) == "dict":
            section_keys = append(section_keys, key)
        else:
            simple_keys = append(simple_keys, key)
        i = i + 1

    i = 0
    while i < len(simple_keys):
        key = simple_keys[i]
        result = result + key + " = " + dumps_value(data[key]) + "\n"
        i = i + 1

    if len(simple_keys) > 0 and len(section_keys) > 0:
        result = result + "\n"

    i = 0
    while i < len(section_keys):
        section = section_keys[i]
        if i > 0:
            result = result + "\n"
        result = result + "[" + section + "]\n"

        section_data = data[section]
        section_ks = keys(section_data)

        j = 0
        while j < len(section_ks):
            key = section_ks[j]
            result = result + key + " = " + dumps_value(section_data[key]) + "\n"
            j = j + 1

        i = i + 1

    return result

def load(toml_str):
    return loads(toml_str)

def dump(data):
    return dumps(data)
