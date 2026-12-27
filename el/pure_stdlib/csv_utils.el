# Pure EL CSV Utilities

def parse_line(line, delim=","):
    fields = []
    cur = ""
    q = false
    i = 0
    while i < len(line):
        c = line[i]
        if c == "\"" and (q or cur == ""):
            if q and i + 1 < len(line) and line[i + 1] == "\"":
                cur = cur + "\""
                i = i + 1
            else:
                q = not q
        elif c == delim and not q:
            fields = append(fields, cur)
            cur = ""
        else:
            cur = cur + c
        i = i + 1
    fields = append(fields, cur)
    return fields

def parse(text, delim=","):
    result = []
    lines = splitlines(text)
    for l in lines:
        s = strip(l)
        if s != "":
            result = append(result, parse_line(s, delim))
    return result

def format_row(fields, delim=","):
    result = []
    for v in fields:
        vs = str(v)
        if delim in vs or "\"" in vs or "\n" in vs:
            vs = "\"" + replace(vs, "\"", "\"\"") + "\""
        result = append(result, vs)
    return join(delim, result)

def format(rows, delim=","):
    lines = []
    for r in rows:
        lines = append(lines, format_row(r, delim))
    return join("\n", lines)
