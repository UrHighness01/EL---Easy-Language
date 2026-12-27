# Pure EL CSV module
# Simple CSV reading and writing

QUOTE_MINIMAL = 0
QUOTE_ALL = 1
QUOTE_NONNUMERIC = 2
QUOTE_NONE = 3

Error = ValueError

_FIELD_SIZE_LIMIT = [131072]

def field_size_limit(new_limit=null):
    old = _FIELD_SIZE_LIMIT[0]
    if new_limit is not null:
        _FIELD_SIZE_LIMIT[0] = new_limit
    return old

def _is_numeric_field(value):
    vtype = type(value)
    return vtype == "int" or vtype == "float" or vtype == "complex"

def parse_line(line, delimiter):
    if not line:
        return []

    fields = []
    current = ""
    in_quotes = false
    i = 0

    while i < len(line):
        char = line[i]

        if char == "\"" and (in_quotes or current == ""):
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

        if char == "\"" and (in_quotes or current == ""):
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

def escape_field(field, delimiter, quoting=QUOTE_MINIMAL, original_value=null):
    needs_quotes = (quoting == QUOTE_ALL)

    if quoting == QUOTE_NONNUMERIC and not _is_numeric_field(original_value):
        needs_quotes = true

    if "\"" in field:
        needs_quotes = true
        field = replace(field, "\"", "\"\"")

    if delimiter in field or "\n" in field or "\r" in field:
        needs_quotes = true

    if quoting == QUOTE_NONE:
        if needs_quotes:
            raise Error("need to escape, but no escapechar set")
        return field

    if needs_quotes:
        return "\"" + field + "\""
    return field

def format_row(row, delimiter, quoting=QUOTE_MINIMAL):
    if not delimiter:
        delimiter = ","

    escaped = []
    i = 0
    while i < len(row):
        original_value = row[i]
        escaped = append(escaped, escape_field(str(original_value), delimiter, quoting, original_value))
        i = i + 1

    return join(delimiter, escaped)

def writer(rows, delimiter=",", quoting=QUOTE_MINIMAL):
    if not delimiter:
        delimiter = ","

    lines = []
    i = 0
    while i < len(rows):
        line = format_row(rows[i], delimiter, quoting)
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

def DictWriter(rows, headers, delimiter=",", quoting=QUOTE_MINIMAL):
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

    return writer(output_rows, delimiter, quoting)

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
