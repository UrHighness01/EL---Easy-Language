# Pure EL YAML module
# Simple YAML parsing (subset of YAML spec)

def trim_line(line):
    return strip(line)

def count_indent(line):
    count = 0
    i = 0
    while i < len(line):
        if line[i] == " ":
            count = count + 1
        elif line[i] == "\t":
            count = count + 4
        else:
            break
        i = i + 1
    return count

def is_comment(line):
    trimmed = trim_line(line)
    return len(trimmed) == 0 or trimmed[0] == "#"

def unescape_double_quoted(inner):
    result = ""
    k = 0
    while k < len(inner):
        ch = inner[k]
        if ch == "\\" and k + 1 < len(inner):
            nxt = inner[k + 1]
            if nxt == "n":
                result = result + "\n"
                k = k + 2
                continue
            elif nxt == "t":
                result = result + "\t"
                k = k + 2
                continue
            elif nxt == "\"":
                result = result + "\""
                k = k + 2
                continue
            elif nxt == "\\":
                result = result + "\\"
                k = k + 2
                continue
            else:
                result = result + ch
                k = k + 1
                continue
        else:
            result = result + ch
            k = k + 1
    return result

def parse_scalar(value):
    trimmed = strip(value)

    if trimmed == "true" or trimmed == "yes" or trimmed == "on":
        return true
    elif trimmed == "false" or trimmed == "no" or trimmed == "off":
        return false
    elif trimmed == "null" or trimmed == "~" or len(trimmed) == 0:
        return null

    if trimmed[0] == "\"" or trimmed[0] == "'":
        if len(trimmed) >= 2 and trimmed[len(trimmed) - 1] == trimmed[0]:
            inner = trimmed[1:len(trimmed) - 1]
            if trimmed[0] == "\"":
                return unescape_double_quoted(inner)
            return inner
        return trimmed

    if trimmed[0] == "-" or (trimmed[0] >= "0" and trimmed[0] <= "9"):
        if "." in trimmed:
            return float(trimmed)
        else:
            return int(trimmed)

    return trimmed

def parse_yaml_lines(lines, start_idx, base_indent):
    if start_idx >= len(lines):
        return [null, start_idx]

    first_line = lines[start_idx]
    if is_comment(first_line):
        return parse_yaml_lines(lines, start_idx + 1, base_indent)

    first_indent = count_indent(first_line)
    trimmed_first = trim_line(first_line)

    if trimmed_first[0] == "-" and (len(trimmed_first) == 1 or trimmed_first[1] == " "):
        result = []
        idx = start_idx

        while idx < len(lines):
            line = lines[idx]
            if is_comment(line):
                idx = idx + 1
                continue

            indent = count_indent(line)
            if indent < first_indent:
                break

            trimmed = trim_line(line)
            if len(trimmed) == 0:
                idx = idx + 1
                continue

            if indent == first_indent and trimmed[0] == "-" and (len(trimmed) == 1 or trimmed[1] == " "):
                rest = strip(trimmed[1:])

                if len(rest) == 0:
                    idx = idx + 1
                    sub_result = parse_yaml_lines(lines, idx, first_indent + 2)
                    value = sub_result[0]
                    idx = sub_result[1]
                    result = append(result, value)
                elif ":" in rest:
                    item_dict = {}
                    colon_pos = find(rest, ":")
                    key = strip(rest[0:colon_pos])
                    val_str = strip(rest[colon_pos + 1:])

                    if len(val_str) > 0:
                        item_dict[key] = parse_scalar(val_str)
                    else:
                        item_dict[key] = null

                    idx = idx + 1

                    while idx < len(lines):
                        next_line = lines[idx]
                        if is_comment(next_line):
                            idx = idx + 1
                            continue

                        next_indent = count_indent(next_line)
                        if next_indent <= first_indent:
                            break

                        next_trimmed = trim_line(next_line)
                        if len(next_trimmed) == 0:
                            idx = idx + 1
                            continue

                        if next_trimmed[0] == "-":
                            break

                        if ":" in next_trimmed:
                            colon_pos = find(next_trimmed, ":")
                            key = strip(next_trimmed[0:colon_pos])
                            val_str = strip(next_trimmed[colon_pos + 1:])

                            if len(val_str) > 0:
                                item_dict[key] = parse_scalar(val_str)
                            else:
                                item_dict[key] = null
                            idx = idx + 1
                        else:
                            break

                    result = append(result, item_dict)
                else:
                    result = append(result, parse_scalar(rest))
                    idx = idx + 1
            elif indent > first_indent:
                sub_result = parse_yaml_lines(lines, idx, indent)
                value = sub_result[0]
                idx = sub_result[1]
                if len(result) > 0:
                    result[len(result) - 1] = value
                else:
                    result = append(result, value)
            else:
                break

        return [result, idx]

    elif ":" in trimmed_first:
        obj = {}
        idx = start_idx

        while idx < len(lines):
            line = lines[idx]
            if is_comment(line):
                idx = idx + 1
                continue

            indent = count_indent(line)
            if indent < first_indent:
                break

            trimmed = trim_line(line)
            if len(trimmed) == 0:
                idx = idx + 1
                continue

            if indent == first_indent and ":" in trimmed:
                colon_pos = find(trimmed, ":")
                key = strip(trimmed[0:colon_pos])
                value_str = strip(trimmed[colon_pos + 1:])

                if len(value_str) == 0:
                    idx = idx + 1
                    if idx < len(lines):
                        next_indent = count_indent(lines[idx])
                        if next_indent > first_indent:
                            sub_result = parse_yaml_lines(lines, idx, next_indent)
                            obj[key] = sub_result[0]
                            idx = sub_result[1]
                        else:
                            obj[key] = null
                    else:
                        obj[key] = null
                else:
                    obj[key] = parse_scalar(value_str)
                    idx = idx + 1
            else:
                break

        return [obj, idx]

    else:
        return [parse_scalar(trimmed_first), start_idx + 1]

def loads(yaml_str):
    lines = splitlines(yaml_str)

    non_empty_idx = 0
    while non_empty_idx < len(lines):
        if not is_comment(lines[non_empty_idx]):
            break
        non_empty_idx = non_empty_idx + 1

    if non_empty_idx >= len(lines):
        return null

    result = parse_yaml_lines(lines, non_empty_idx, 0)
    return result[0]

def dump_value(value, indent_level):
    vtype = type(value)
    indent_str = ""
    i = 0
    while i < indent_level * 2:
        indent_str = indent_str + " "
        i = i + 1

    if vtype == "str":
        if len(value) == 0:
            return "\"\""
        needs_quote = "\n" in value or ":" in value or "#" in value or "\"" in value or value[0] == "-"
        if needs_quote:
            escaped = ""
            k = 0
            while k < len(value):
                ch = value[k]
                if ch == "\\":
                    escaped = escaped + "\\\\"
                elif ch == "\n":
                    escaped = escaped + "\\n"
                elif ch == "\"":
                    escaped = escaped + "\\\""
                else:
                    escaped = escaped + ch
                k = k + 1
            return "\"" + escaped + "\""
        return value
    elif vtype == "int" or vtype == "float":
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

        result = ""
        i = 0
        while i < len(value):
            item = value[i]
            item_type = type(item)

            if i > 0:
                result = result + "\n"

            j = 0
            while j < indent_level * 2:
                result = result + " "
                j = j + 1

            result = result + "- "

            if item_type == "dict" or item_type == "list":
                result = result + "\n"
                result = result + dump_value(item, indent_level + 1)
            else:
                result = result + dump_value(item, 0)

            i = i + 1

        return result
    elif vtype == "dict":
        ks = keys(value)
        if len(ks) == 0:
            return "{}"

        result = ""
        i = 0
        while i < len(ks):
            key = ks[i]
            val = value[key]
            val_type = type(val)

            if i > 0:
                result = result + "\n"

            j = 0
            while j < indent_level * 2:
                result = result + " "
                j = j + 1

            result = result + key + ": "

            if val_type == "dict" or val_type == "list":
                result = result + "\n"
                result = result + dump_value(val, indent_level + 1)
            else:
                result = result + dump_value(val, 0)

            i = i + 1

        return result
    else:
        return str(value)

def dumps(value):
    return dump_value(value, 0)

def load(yaml_str):
    return loads(yaml_str)

def dump(value):
    return dumps(value)

# PyYAML's standard spellings for the same operations - `yaml.safe_load`/
# `yaml.safe_dump` are what most real-world Python code calls, but this
# module only exposed loads/dumps.
safe_load = loads
safe_dump = dumps
