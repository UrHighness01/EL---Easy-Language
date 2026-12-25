# Pure EL CSV module
# Simple CSV reading and writing

def parse_line(line, delimiter):
    if not line:
        return []

    fields = []
    current = ""
    in_quotes = false
    i = 0

    while i < len(line):
        char = line[i]

        if char == "\"":
            if in_quotes and i + 1 < len(line) and line[i + 1] == "\"":
                current = current + "\""
                i = i + 1
            else:
                in_quotes = not in_quotes
        elif char == delimiter and not in_quotes:
            fields = append(fields, current)
            current = ""
        else:
            current = current + char

        i = i + 1

    fields = append(fields, current)
    return fields

def reader(text, delimiter=","):
    # Parses the whole text as one stream rather than pre-splitting into
    # lines, since RFC 4180 allows a quoted field to contain a literal
    # newline - splitting on newlines first (the previous approach) broke
    # such fields across two rows and corrupted the data silently.
    if not delimiter:
        delimiter = ","

    rows = []
    fields = []
    current = ""
    in_quotes = false
    row_has_content = false
    i = 0
    n = len(text)

    while i < n:
        char = text[i]

        if char == "\"":
            if in_quotes and i + 1 < n and text[i + 1] == "\"":
                current = current + "\""
                i = i + 1
            else:
                in_quotes = not in_quotes
            row_has_content = true
        elif char == delimiter and not in_quotes:
            fields = append(fields, current)
            current = ""
            row_has_content = true
        elif (char == "\n" or char == "\r") and not in_quotes:
            if char == "\r" and i + 1 < n and text[i + 1] == "\n":
                i = i + 1
            if row_has_content or len(fields) > 0 or current != "":
                fields = append(fields, current)
                rows = append(rows, fields)
            fields = []
            current = ""
            row_has_content = false
        else:
            current = current + char
            row_has_content = true

        i = i + 1

    if row_has_content or len(fields) > 0 or current != "":
        fields = append(fields, current)
        rows = append(rows, fields)

    return rows

def escape_field(field, delimiter):
    needs_quotes = false

    if "\"" in field:
        needs_quotes = true
        field = replace(field, "\"", "\"\"")

    if delimiter in field or "\n" in field or "\r" in field:
        needs_quotes = true

    if needs_quotes:
        return "\"" + field + "\""
    return field

def format_row(row, delimiter):
    if not delimiter:
        delimiter = ","

    escaped = []
    i = 0
    while i < len(row):
        escaped = append(escaped, escape_field(str(row[i]), delimiter))
        i = i + 1

    return join(delimiter, escaped)

def writer(rows, delimiter=","):
    if not delimiter:
        delimiter = ","

    lines = []
    i = 0
    while i < len(rows):
        line = format_row(rows[i], delimiter)
        lines = append(lines, line)
        i = i + 1

    return join("\n", lines)

def DictReader(text, delimiter=","):
    if not delimiter:
        delimiter = ","

    rows = reader(text, delimiter)
    if len(rows) == 0:
        return []

    headers = rows[0]
    result = []
    i = 1
    while i < len(rows):
        row_dict = {}
        j = 0
        while j < len(headers) and j < len(rows[i]):
            row_dict[headers[j]] = rows[i][j]
            j = j + 1
        result = append(result, row_dict)
        i = i + 1

    return result

def DictWriter(rows, headers, delimiter=","):
    if not delimiter:
        delimiter = ","

    output_rows = [headers]
    i = 0
    while i < len(rows):
        row = []
        j = 0
        while j < len(headers):
            key = headers[j]
            if key in keys(rows[i]):
                value = rows[i][key]
            else:
                value = ""
            row = append(row, value)
            j = j + 1
        output_rows = append(output_rows, row)
        i = i + 1

    return writer(output_rows, delimiter)

def count_columns(text, delimiter=","):
    if not delimiter:
        delimiter = ","
    rows = reader(text, delimiter)
    if len(rows) > 0:
        return len(rows[0])
    return 0

def count_rows(text, delimiter=","):
    if not delimiter:
        delimiter = ","
    rows = reader(text, delimiter)
    return len(rows)

def get_column(text, col_index, delimiter=","):
    if not delimiter:
        delimiter = ","
    rows = reader(text, delimiter)
    result = []
    i = 0
    while i < len(rows):
        if col_index < len(rows[i]):
            result = append(result, rows[i][col_index])
        i = i + 1
    return result

def get_column_by_name(text, col_name, delimiter=","):
    if not delimiter:
        delimiter = ","
    rows = reader(text, delimiter)
    if len(rows) == 0:
        return []

    headers = rows[0]
    col_index = -1
    i = 0
    while i < len(headers):
        if headers[i] == col_name:
            col_index = i
            break
        i = i + 1

    if col_index == -1:
        return []

    result = []
    i = 1
    while i < len(rows):
        if col_index < len(rows[i]):
            result = append(result, rows[i][col_index])
        i = i + 1
    return result
