# Pure EL CLI Module
# CLI-specific utilities for building interactive terminal apps in pure EL

def confirm(prompt_text, default=false):
    d = "y" if default else "n"
    print(str(prompt_text) + " [" + d + "]: ")
    line = input()
    if line == "":
        return bool(default)
    l = strip(lower(line))
    return l == "y" or l == "yes" or l == "true" or l == "1"

def ask(prompt_text, default=null):
    print(str(prompt_text) + ": ")
    line = input()
    if line == "" and default != null:
        return default
    return line

def choose_index(title, options):
    print("")
    print(str(title))
    i = 0
    while i < len(options):
        print("  " + str(i + 1) + ". " + str(options[i]))
        i = i + 1
    print("")
    line = input("Choice [1-" + str(len(options)) + "]: ")
    try:
        n = int(line)
        if n >= 1 and n <= len(options):
            return n - 1
    except e:
        pass
    return -1

def choose_value(title, options):
    idx = choose_index(title, options)
    if idx >= 0 and idx < len(options):
        return options[idx]
    return null

def spinner_char(seq):
    frames = ["|", "/", "-", "\\"]
    return frames[seq % 4]

def status_ok(label):
    esc = chr(27)
    return esc + "[32m[OK]" + esc + "[0m " + str(label)

def status_fail(label, detail=null):
    esc = chr(27)
    result = esc + "[31m[FAIL]" + esc + "[0m " + str(label)
    if detail != null:
        result = result + " (" + str(detail) + ")"
    return result

def status_skip(label):
    esc = chr(27)
    return esc + "[33m[SKIP]" + esc + "[0m " + str(label)

def status_info(label):
    esc = chr(27)
    return esc + "[36m[INFO]" + esc + "[0m " + str(label)
