# Pure EL Dotenv Module
# .env file parsing without Python FFI
#
# API:
#   dotenv.parse(text) -> dict of key=value pairs
#   dotenv.parse_file(filepath) -> dict from file
#   dotenv.get(key, default=null) -> value from last parsed env
#   dotenv.set(key, value) -> set a value

_last_env = {}

def _parse_value(val):
    s = str(strip(val))
    if len(s) >= 2:
        if (s[0] == "\"" and s[-1] == "\"") or (s[0] == "'" and s[-1] == "'"):
            return s[1:len(s)-1]
    return s

def parse(text):
    env = {}
    lines = splitlines(text)
    i = 0
    while i < len(lines):
        line = strip(lines[i])
        if line == "":
            i = i + 1
            continue
        if line[0] == "#":
            i = i + 1
            continue
        eq = find(line, "=")
        if eq > 0:
            key = strip(line[0:eq])
            val = line[eq + 1:]
            # Handle export prefix
            if key[0:7] == "export ":
                key = strip(key[7:])
            # Handle inline comments (only outside quoted values; a value
            # wrapped in single or double quotes is taken literally,
            # matching python-dotenv, with anything after the closing
            # quote - including a trailing "# comment" - discarded)
            val_lead = strip(val)
            if len(val_lead) >= 1 and (val_lead[0] == "\"" or val_lead[0] == "'"):
                quote_char = val_lead[0]
                close_pos = -1
                j = 1
                while j < len(val_lead):
                    if val_lead[j] == quote_char:
                        close_pos = j
                        break
                    j = j + 1
                if close_pos >= 0:
                    val = val_lead[0:close_pos + 1]
                else:
                    val = val_lead
            else:
                comment_pos = -1
                in_q = false
                j = 0
                while j < len(val):
                    if val[j] == "\"":
                        in_q = not in_q
                    elif val[j] == "#" and not in_q:
                        comment_pos = j
                        break
                    j = j + 1
                if comment_pos >= 0:
                    val = val[0:comment_pos]
            val = strip(val)
            env[key] = _parse_value(val)
        i = i + 1

    # Merge into global _last_env
    for k in env:
        _last_env[k] = env[k]

    return env

def parse_file(filepath):
    f = open(str(filepath), "r")
    text = f.read()
    f.close()
    return parse(text)

def get(key, default=null):
    if key in _last_env:
        return _last_env[key]
    return default

def set(key, value):
    _last_env[str(key)] = value
