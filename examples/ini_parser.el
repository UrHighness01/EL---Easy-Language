# EL INI Parser
# A complete INI configuration file parser written in pure EL
#
# Features:
#   - Parse INI files with [sections], key=value, comments (# and ;)
#   - Support multi-line values (continuation lines)
#   - Handle quoted values
#   - Type coercion (int, float, bool)
#   - Write INI files
#   - Get/set values programmatically
#
# Usage:
#   import ini_parser
#   config = ini_parser.parse("[section]\\nkey=value")
#   val = ini_parser.get(config, "section", "key", "default")
#   ini_parser.set(config, "section", "key", "newvalue")
#   output = ini_parser.stringify(config)

def _strip_comment(line):
    in_quote = false
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\"":
            in_quote = not in_quote
        elif (ch == "#" or ch == ";") and not in_quote:
            return strip(line[0:i])
        i = i + 1
    return strip(line)

def parse(text):
    config = {}
    current_section = null
    lines = splitlines(text)
    i = 0
    while i < len(lines):
        raw_line = lines[i]
        stripped = strip(raw_line)
        if stripped == "":
            i = i + 1
            continue

        # Section header
        if len(stripped) > 0 and stripped[0] == "[":
            end = find(stripped, "]")
            if end >= 0:
                section_name = stripped[1:end]
                current_section = section_name
                if not section_name in config:
                    config[section_name] = {}
                i = i + 1
                continue

        # Comment line
        if len(stripped) > 0 and (stripped[0] == "#" or stripped[0] == ";"):
            i = i + 1
            continue

        # Key=value line
        eq_pos = -1
        j = 0
        in_q = false
        while j < len(stripped):
            if stripped[j] == "\"":
                in_q = not in_q
            elif stripped[j] == "=" and not in_q:
                eq_pos = j
                break
            j = j + 1

        if eq_pos > 0:
            key = strip(stripped[0:eq_pos])
            val = strip(stripped[eq_pos + 1:])

            # Handle multi-line values (continuation with indentation)
            val_lines = [val]
            k = i + 1
            while k < len(lines):
                next_line = lines[k]
                if len(next_line) > 0 and (next_line[0] == " " or next_line[0] == "\t"):
                    val_lines = append(val_lines, strip(next_line))
                    k = k + 1
                else:
                    break

            full_val = join("\n", val_lines)
            typed_val = _coerce(full_val)

            if current_section == null:
                if not "DEFAULT" in config:
                    config["DEFAULT"] = {}
                config["DEFAULT"][key] = typed_val
            else:
                config[current_section][key] = typed_val

            if k > i + 1:
                i = k
                continue

        i = i + 1

    return config

def _coerce(val):
    s = str(val)
    if s == "true" or s == "True" or s == "TRUE" or s == "yes" or s == "Yes" or s == "YES" or s == "on" or s == "On" or s == "ON":
        return true
    if s == "false" or s == "False" or s == "FALSE" or s == "no" or s == "No" or s == "NO" or s == "off" or s == "Off" or s == "OFF":
        return false
    if s == "null" or s == "Null" or s == "NULL" or s == "None" or s == "none":
        return null
    if isdigit(s):
        return int(s)
    if _is_float(s):
        return float(s)
    # Strip quotes if present
    if len(s) >= 2 and s[0] == "\"" and s[-1] == "\"":
        return s[1:len(s)-1]
    return s

def _is_float(s):
    parts = split(s, ".")
    if len(parts) == 2:
        if len(parts[0]) == 0:
            return isdigit(parts[1]) and len(parts[1]) > 0
        if len(parts[1]) == 0:
            return isdigit(parts[0]) and len(parts[0]) > 0
        return isdigit(parts[0]) and isdigit(parts[1])
    return false

def get(config, section, key, default=null):
    if section in config:
        sec = config[section]
        if key in sec:
            return sec[key]
    if "DEFAULT" in config:
        def_sec = config["DEFAULT"]
        if key in def_sec:
            return def_sec[key]
    return default

def set(config, section, key, value):
    if not section in config:
        config[section] = {}
    config[section][key] = value

def has_section(config, section):
    return section in config and section != "DEFAULT"

def has_option(config, section, key):
    if section in config:
        sec = config[section]
        if key in sec:
            return true
    return false

def sections(config):
    result = []
    for k in config:
        if k != "DEFAULT":
            result = append(result, k)
    return result

def options(config, section):
    if section in config:
        sec = config[section]
        result = []
        for k in sec:
            result = append(result, k)
        return result
    return []

def stringify(config):
    lines = []
    for section_name in keys(config):
        sec = config[section_name]
        if section_name == "DEFAULT":
            for key in keys(sec):
                val = sec[key]
                lines = append(lines, key + "=" + str(val))
        else:
            lines = append(lines, "[" + section_name + "]")
            for key in keys(sec):
                val = sec[key]
                lines = append(lines, key + "=" + str(val))
            lines = append(lines, "")
    return join("\n", lines)

def remove_section(config, section):
    if section in config:
        new_config = {}
        for k in keys(config):
            if k != section:
                new_config[k] = config[k]
        return new_config
    return config

def remove_option(config, section, key):
    if section in config:
        sec = config[section]
        if key in sec:
            new_sec = {}
            for k in keys(sec):
                if k != key:
                    new_sec[k] = sec[k]
            config[section] = new_sec
    return config
