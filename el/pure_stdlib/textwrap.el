# Pure EL Textwrap Module - text wrapping and formatting

def wrap(text, width=70):
    s = str(text)
    w = int(width)
    words = split(s, " ")
    lines = []
    current = ""
    i = 0
    while i < len(words):
        word = words[i]
        if current == "":
            current = word
        elif len(current) + 1 + len(word) <= w:
            current = current + " " + word
        else:
            lines = append(lines, current)
            current = word
        i = i + 1
    if current != "":
        lines = append(lines, current)
    return join("\n", lines)

def fill(text, width=70):
    return wrap(text, width)

def shorten(text, width=70, placeholder="..."):
    s = str(text)
    w = int(width)
    if len(s) <= w:
        return s
    return s[0:w - len(placeholder)] + placeholder

def indent(text, prefix="  ", predicate=null):
    lines = splitlines(str(text))
    result = []
    i = 0
    while i < len(lines):
        if predicate == null:
            result = append(result, prefix + lines[i])
        elif predicate(i, lines[i]):
            result = append(result, prefix + lines[i])
        else:
            result = append(result, lines[i])
        i = i + 1
    return join("\n", result)

def dedent(text):
    lines = splitlines(str(text))
    min_indent = null
    i = 0
    while i < len(lines):
        s = lines[i]
        if strip(s) != "":
            spaces = 0
            j = 0
            while j < len(s) and s[j] == " ":
                spaces = spaces + 1
                j = j + 1
            if min_indent == null or spaces < min_indent:
                min_indent = spaces
        i = i + 1
    if min_indent == null or min_indent == 0:
        return text
    result = []
    i = 0
    while i < len(lines):
        s = lines[i]
        if len(s) >= min_indent:
            result = append(result, s[min_indent:])
        else:
            result = append(result, s)
        i = i + 1
    return join("\n", result)
