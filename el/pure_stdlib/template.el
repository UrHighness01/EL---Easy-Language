# Pure EL Template Module
# Simple string template engine without Python FFI
#
# API:
#   template.render(template_str, data) -> string
#   template.compile(template_str) -> compiled template parts
#
# Syntax: {{ key }} for variable, {% if condition %}...{% endif %} etc.
# Simplified: just {{ key }} substitution for now.

def render(t, data):
    s = str(t)
    result = ""
    i = 0
    while i < len(s):
        # {{ ... }} substitution
        if i + 1 < len(s) and s[i] == "{" and s[i + 1] == "{":
            end = _find_end(s, i + 2)
            if end > i:
                key = strip(s[i + 2:end])
                if key in data:
                    result = result + str(data[key])
                else:
                    result = result + "{{" + key + "}}"
                i = end + 2
                continue
        result = result + s[i]
        i = i + 1
    return result

def _find_end(s, start):
    while start < len(s):
        if s[start] == "}" and start + 1 < len(s) and s[start + 1] == "}":
            return start
        start = start + 1
    return -1

def compile(t):
    parts = []
    s = str(t)
    i = 0
    last_end = 0
    while i < len(s):
        if i + 1 < len(s) and s[i] == "{" and s[i + 1] == "{":
            if i > last_end:
                parts = append(parts, {"type": "literal", "value": s[last_end:i]})
            end = _find_end(s, i + 2)
            if end > i:
                key = strip(s[i + 2:end])
                parts = append(parts, {"type": "var", "key": key})
                i = end + 2
                last_end = i
                continue
        i = i + 1
    if last_end < len(s):
        parts = append(parts, {"type": "literal", "value": s[last_end:]})
    return parts

def render_compiled(parts, data):
    result = ""
    i = 0
    while i < len(parts):
        p = parts[i]
        if p["type"] == "literal":
            result = result + p["value"]
        elif p["type"] == "var":
            key = p["key"]
            if key in data:
                result = result + str(data[key])
            else:
                result = result + "{{" + key + "}}"
        i = i + 1
    return result
