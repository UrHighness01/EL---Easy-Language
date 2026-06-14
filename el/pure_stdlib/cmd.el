# Pure EL Command-Line Utilities Module
# CLI helpers for building terminal tools in pure EL

_ESC = chr(27)

def red(text):
    return _ESC + "[31m" + str(text) + _ESC + "[0m"

def green(text):
    return _ESC + "[32m" + str(text) + _ESC + "[0m"

def yellow(text):
    return _ESC + "[33m" + str(text) + _ESC + "[0m"

def blue(text):
    return _ESC + "[34m" + str(text) + _ESC + "[0m"

def bold(text):
    return _ESC + "[1m" + str(text) + _ESC + "[0m"

def dim(text):
    return _ESC + "[2m" + str(text) + _ESC + "[0m"

def header(text, char="="):
    n = len(text)
    line = ""
    i = 0
    while i < n + 4:
        line = line + char
        i = i + 1
    return line + "\n  " + str(text) + "\n" + line

def table(headers, rows):
    col_count = len(headers)
    col_widths = []
    i = 0
    while i < col_count:
        col_widths = append(col_widths, len(str(headers[i])))
        i = i + 1
    i = 0
    while i < len(rows):
        j = 0
        while j < col_count and j < len(rows[i]):
            v = str(rows[i][j])
            if len(v) > col_widths[j]:
                col_widths[j] = len(v)
            j = j + 1
        i = i + 1

    lines = []
    sep = " | "
    # Header row
    h_line = ""
    j = 0
    while j < col_count:
        if j > 0:
            h_line = h_line + sep
        h = str(headers[j])
        h_line = h_line + h
        needed = col_widths[j] - len(h)
        k = 0
        while k < needed:
            h_line = h_line + " "
            k = k + 1
        j = j + 1
    append(lines, h_line)

    sep_line = ""
    j = 0
    while j < col_count:
        if j > 0:
            sep_line = sep_line + "-+-"
        w = col_widths[j]
        k = 0
        while k < w:
            sep_line = sep_line + "-"
            k = k + 1
        j = j + 1
    append(lines, sep_line)

    i = 0
    while i < len(rows):
        r_line = ""
        j = 0
        while j < col_count:
            if j > 0:
                r_line = r_line + sep
            v = str(rows[i][j]) if j < len(rows[i]) else ""
            r_line = r_line + v
            needed = col_widths[j] - len(v)
            k = 0
            while k < needed:
                r_line = r_line + " "
                k = k + 1
            j = j + 1
        append(lines, r_line)
        i = i + 1

    return join("\n", lines)

def progress(current, total, width=40):
    pct = (int(current) * 100) // int(total)
    filled = (int(current) * width) // int(total)
    bar = "["
    i = 0
    while i < width:
        if i < filled:
            bar = bar + "="
        elif i == filled:
            bar = bar + ">"
        else:
            bar = bar + " "
        i = i + 1
    bar = bar + "] " + str(pct) + "%"
    return bar

def confirm(prompt_text, default="n"):
    print(str(prompt_text) + " [" + default + "]: ")
    line = input()
    if line == "":
        line = default
    return line == "y" or line == "Y" or line == "yes" or line == "Yes"

def menu(title, options):
    print("")
    print(title)
    print("-" * len(title))
    i = 0
    while i < len(options):
        print("  " + str(i + 1) + ". " + str(options[i]))
        i = i + 1
    print("")
    choice_str = input("Enter choice: ")
    try:
        choice = int(choice_str)
        if choice >= 1 and choice <= len(options):
            return choice - 1
    except e:
        pass
    return -1

def spinner(seq, total, prefix=""):
    frames = ["|", "/", "-", "\\"]
    frame = frames[seq % 4]
    print("\r" + prefix + frame, "")
    if seq >= total:
        print("\r" + prefix + "done. ")
