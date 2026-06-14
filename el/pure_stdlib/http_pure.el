# Pure EL HTTP Module — HTTP message parsing

_CRLF = "\r\n"

def parse_status_line(line):
    parts = split(str(line), " ")
    result = {}
    if len(parts) >= 2:
        result["version"] = parts[0]
        result["code"] = int(parts[1])
        result["reason"] = join(parts[2:], " ")
    return result

def parse_headers(lines):
    result = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if line == "":
            break
        colon = find(line, ":")
        if colon > 0:
            key = strip(line[0:colon])
            val = strip(line[colon + 1:])
            key = replace(key, "-", "_")
            key = lower(key)
            result[key] = val
        i = i + 1
    return result

def build_request(method, path, headers, body=null):
    lines = []
    append(lines, str(method) + " " + str(path) + " HTTP/1.1")
    for k in headers:
        h_key = str(k)
        h_display = ""
        parts = split(h_key, "_")
        j = 0
        while j < len(parts):
            if j > 0:
                h_display = h_display + "-"
            p = parts[j]
            if len(p) > 0:
                h_display = h_display + upper(p[0:1]) + p[1:]
            j = j + 1
        append(lines, h_display + ": " + str(headers[k]))
    append(lines, "")
    if body != null:
        append(lines, str(body))
    return join(_CRLF, lines)

def build_response(code, reason, headers, body=null):
    lines = []
    append(lines, "HTTP/1.1 " + str(code) + " " + str(reason))
    for k in headers:
        parts = split(str(k), "_")
        h = ""
        j = 0
        while j < len(parts):
            if j > 0:
                h = h + "-"
            p = parts[j]
            if len(p) > 0:
                h = h + upper(p[0:1]) + p[1:]
            j = j + 1
        append(lines, h + ": " + str(headers[k]))
    append(lines, "")
    if body != null:
        append(lines, str(body))
    return join(_CRLF, lines)

def parse_request(raw):
    lines = splitlines(str(raw))
    if len(lines) == 0:
        return null
    request_line = split(lines[0], " ")
    result = {}
    result["method"] = ""
    result["path"] = ""
    result["version"] = ""
    if len(request_line) >= 1:
        result["method"] = request_line[0]
    if len(request_line) >= 2:
        result["path"] = request_line[1]
    if len(request_line) >= 3:
        result["version"] = request_line[2]
    result["headers"] = parse_headers(lines[1:])
    return result

def _build_statuses():
    s = {}
    s[200] = "OK"
    s[201] = "Created"
    s[204] = "No Content"
    s[301] = "Moved Permanently"
    s[302] = "Found"
    s[304] = "Not Modified"
    s[400] = "Bad Request"
    s[401] = "Unauthorized"
    s[403] = "Forbidden"
    s[404] = "Not Found"
    s[405] = "Method Not Allowed"
    s[409] = "Conflict"
    s[429] = "Too Many Requests"
    s[500] = "Internal Server Error"
    s[502] = "Bad Gateway"
    s[503] = "Service Unavailable"
    return s

def status_text(code):
    statuses = _build_statuses()
    if code in statuses:
        return statuses[code]
    return "Unknown"
