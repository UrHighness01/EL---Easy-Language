# Pure EL INI Parser Module
# INI configuration file parsing without Python FFI

def _strip_inline(s):
    in_quote = false
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\"":
            in_quote = not in_quote
        elif (ch == "#" or ch == ";") and not in_quote:
            return strip(s[0:i])
        i = i + 1
    return strip(s)

def parse(text):
    config = {}
    current = null
    lines = splitlines(text)
    i = 0
    while i < len(lines):
        raw = lines[i]
        s = strip(raw)
        if s == "":
            i = i + 1
            continue
        if s[0] == "#" or s[0] == ";":
            i = i + 1
            continue
        if s[0] == "[":
            end = find(s, "]")
            if end > 0:
                current = s[1:end]
                config[current] = {}
            i = i + 1
            continue
        eq = find(s, "=")
        if eq > 0:
            key = strip(s[0:eq])
            val = _strip_inline(s[eq + 1:])
            if current == null:
                if not ("DEFAULT" in config):
                    config["DEFAULT"] = {}
                config["DEFAULT"][key] = _coerce(val)
            else:
                config[current][key] = _coerce(val)
        i = i + 1
    return config

def _coerce(val):
    s = str(val)
    if s == "true" or s == "True" or s == "TRUE" or s == "yes" or s == "Yes":
        return true
    if s == "false" or s == "False" or s == "FALSE" or s == "no" or s == "No":
        return false
    if s == "null" or s == "Null" or s == "NULL" or s == "None":
        return null
    if isdigit(s):
        return int(s)
    if len(s) > 1 and s[0] == "-" and isdigit(s[1:]):
        return int(s)
    if "." in s:
        try:
            return float(s)
        except e:
            return s
    if len(s) >= 2 and s[0] == "\"" and s[-1] == "\"":
        return s[1:len(s)-1]
    return s

def get(config, section, key, default=null):
    if section in config:
        sec = config[section]
        if key in sec:
            return sec[key]
    if "DEFAULT" in config:
        if key in config["DEFAULT"]:
            return config["DEFAULT"][key]
    return default

def set(config, section, key, value):
    if not (section in config):
        config[section] = {}
    config[section][key] = value

def has_section(config, section):
    return section in config

def has_option(config, section, key):
    if section in config:
        return key in config[section]
    return false

def sections(config):
    result = []
    for k in config:
        result = append(result, k)
    return result

def options(config, section):
    if section in config:
        result = []
        for k in config[section]:
            result = append(result, k)
        return result
    return []

def _format_value(val):
    if isinstance(val, str):
        needs_quote = false
        if "#" in val or ";" in val:
            needs_quote = true
        if len(val) > 0 and (val[0] == " " or val[-1] == " "):
            needs_quote = true
        if val == "true" or val == "false" or val == "null":
            needs_quote = true
        if needs_quote:
            return "\"" + val + "\""
        return val
    return str(val)

def stringify(config):
    lines = []
    for section_name in config:
        sec = config[section_name]
        append(lines, "[" + section_name + "]")
        for key in sec:
            val = sec[key]
            append(lines, key + "=" + _format_value(val))
        append(lines, "")
    return join("\n", lines)

def remove_section(config, section):
    result = {}
    for k in config:
        if k != section:
            result[k] = config[k]
    return result

def remove_option(config, section, key):
    if section in config:
        sec = config[section]
        if key in sec:
            new_sec = {}
            for k in sec:
                if k != key:
                    new_sec[k] = sec[k]
            config[section] = new_sec
    return config
