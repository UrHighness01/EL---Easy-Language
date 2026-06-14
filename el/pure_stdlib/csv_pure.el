# Pure EL CSV Module — CSV generation/parsing in pure EL

def parse_line(line, delimiter=","):
    fields = []
    current = ""
    in_quotes = false
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\"":
            if in_quotes and i + 1 < len(line) and line[i + 1] == "\"":
                current = current + "\""
                i = i + 1
            else:
                in_quotes = not in_quotes
        elif ch == delimiter and not in_quotes:
            fields = append(fields, current)
            current = ""
        else:
            current = current + ch
        i = i + 1
    fields = append(fields, current)
    return fields

def parse(text, delimiter=","):
    lines = splitlines(text)
    result = []
    i = 0
    while i < len(lines):
        line = strip(lines[i])
        if line != "":
            result = append(result, parse_line(line, delimiter))
        i = i + 1
    return result

def format_row(fields, delimiter=","):
    result = []
    i = 0
    while i < len(fields):
        val = str(fields[i])
        if delimiter in val or "\"" in val or "\n" in val:
            val = "\"" + replace(val, "\"", "\"\"") + "\""
        result = append(result, val)
        i = i + 1
    return join(delimiter, result)

def format(rows, delimiter=","):
    lines = []
    i = 0
    while i < len(rows):
        lines = append(lines, format_row(rows[i], delimiter))
        i = i + 1
    return join("\n", lines)

def dict_reader(text, delimiter=","):
    rows = parse(text, delimiter)
    if len(rows) == 0:
        return []
    headers = rows[0]
    result = []
    i = 1
    while i < len(rows):
        row = {}
        j = 0
        while j < len(headers) and j < len(rows[i]):
            row[headers[j]] = rows[i][j]
            j = j + 1
        result = append(result, row)
        i = i + 1
    return result

def dict_writer(rows, headers, delimiter=","):
    output = [headers]
    i = 0
    while i < len(rows):
        row = []
        j = 0
        while j < len(headers):
            h = headers[j]
            if h in rows[i]:
                row = append(row, rows[i][h])
            else:
                row = append(row, "")
            j = j + 1
        output = append(output, row)
        i = i + 1
    return format(output, delimiter)
