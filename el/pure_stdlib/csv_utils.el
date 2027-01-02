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
    # Scans the whole text as one stream rather than pre-splitting into
    # lines, since RFC 4180 allows a quoted field to contain a literal
    # newline - splitting on newlines first broke such fields across two
    # rows and corrupted the data silently (same bug already fixed in
    # csv.el's reader() for this exact reason).
    result = []
    fields = []
    cur = ""
    q = false
    row_has_content = false
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\"" and (q or cur == ""):
            if q and i + 1 < n and text[i + 1] == "\"":
                cur = cur + "\""
                i = i + 1
            else:
                q = not q
            row_has_content = true
        elif c == delim and not q:
            fields = append(fields, cur)
            cur = ""
            row_has_content = true
        elif (c == "\n" or c == "\r") and not q:
            if c == "\r" and i + 1 < n and text[i + 1] == "\n":
                i = i + 1
            if row_has_content or len(fields) > 0 or cur != "":
                fields = append(fields, cur)
                result = append(result, fields)
            fields = []
            cur = ""
            row_has_content = false
        else:
            cur = cur + c
            row_has_content = true
        i = i + 1
    if row_has_content or len(fields) > 0 or cur != "":
        fields = append(fields, cur)
        result = append(result, fields)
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
