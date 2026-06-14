# Pure EL Console Module
# Console input/output utilities

def read_line(prompt=""):
    if prompt != "":
        print(prompt, "")
    return input()

def read_int(prompt=""):
    line = read_line(prompt)
    try:
        return int(line)
    except e:
        return 0

def read_float(prompt=""):
    line = read_line(prompt)
    try:
        return float(line)
    except e:
        return 0.0

def read_bool(prompt=""):
    line = read_line(prompt)
    l = lower(strip(line))
    return l == "y" or l == "yes" or l == "true" or l == "1"

def pause(msg="Press Enter to continue..."):
    read_line(msg)

def clear():
    esc = chr(27)
    print(esc + "[2J" + esc + "[1;1H")

def title(text):
    esc = chr(27)
    clear()
    print(esc + "[1m" + str(text) + esc + "[0m")
    print("-" * len(str(text)))
    print("")

def rule(char="-", width=50):
    result = ""
    i = 0
    while i < width:
        result = result + char
        i = i + 1
    print(result)

def columns(items, col_count=3, padding=2):
    lines = []
    i = 0
    while i < len(items):
        line = ""
        j = 0
        while j < col_count and i < len(items):
            item = str(items[i])
            line = line + item
            pad_needed = padding + (20 - len(item))
            if pad_needed > 0:
                k = 0
                while k < pad_needed:
                    line = line + " "
                    k = k + 1
            j = j + 1
            i = i + 1
        lines = append(lines, line)
    return join("\n", lines)
