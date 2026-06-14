# Pure EL INI Parser Module - INI config in pure EL

def parse(text):
    config = {}
    current = null
    lines = splitlines(text)
    i = 0
    while i < len(lines):
        s = strip(lines[i])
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
                if not (current in config):
                    config[current] = {}
            i = i + 1
            continue
        eq = find(s, "=")
        if eq > 0:
            key = strip(s[0:eq])
            val = strip(s[eq + 1:])
            if current == null:
                if not ("DEFAULT" in config):
                    config["DEFAULT"] = {}
                config["DEFAULT"][key] = _coerce(val)
            else:
                config[current][key] = _coerce(val)
        i = i + 1
    return config

def _coerce(v):
    s = str(v)
    if s == "true" or s == "True" or s == "TRUE":
        return true
    if s == "false" or s == "False" or s == "FALSE":
        return false
    if isdigit(s):
        return int(s)
    return s

def get(config, section, key, default=null):
    if section in config and key in config[section]:
        return config[section][key]
    return default

def set(config, section, key, value):
    if not (section in config):
        config[section] = {}
    config[section][key] = value

def sections(config):
    r = []
    for k in config:
        r = append(r, k)
    return r

def stringify(config):
    lines = []
    for s_name in config:
        append(lines, "[" + s_name + "]")
        for k in config[s_name]:
            append(lines, k + "=" + str(config[s_name][k]))
        append(lines, "")
    return join("\n", lines)
