# Pure EL ANSI Module
# Advanced ANSI terminal control without Python FFI

ESC = chr(27)

def cursor_up(n=1):
    return ESC + "[" + str(n) + "A"

def cursor_down(n=1):
    return ESC + "[" + str(n) + "B"

def cursor_right(n=1):
    return ESC + "[" + str(n) + "C"

def cursor_left(n=1):
    return ESC + "[" + str(n) + "D"

def cursor_pos(row=1, col=1):
    return ESC + "[" + str(row) + ";" + str(col) + "H"

def cursor_save():
    return ESC + "7"

def cursor_restore():
    return ESC + "8"

def clear_screen():
    return ESC + "[2J" + cursor_pos(1, 1)

def clear_line():
    return ESC + "[2K"

def clear_to_eol():
    return ESC + "[K"

def hide_cursor():
    return ESC + "[?25l"

def show_cursor():
    return ESC + "[?25h"

def fg(r, g, b):
    return ESC + "[38;2;" + str(r) + ";" + str(g) + ";" + str(b) + "m"

def bg(r, g, b):
    return ESC + "[48;2;" + str(r) + ";" + str(g) + ";" + str(b) + "m"

def reset():
    return ESC + "[0m"

def bold():
    return ESC + "[1m"

def dim():
    return ESC + "[2m"

def italic():
    return ESC + "[3m"

def underline():
    return ESC + "[4m"

def blink():
    return ESC + "[5m"

def reverse():
    return ESC + "[7m"

def color256(code):
    return ESC + "[38;5;" + str(int(code)) + "m"

def bg256(code):
    return ESC + "[48;5;" + str(int(code)) + "m"

def color_table():
    result = ""
    i = 0
    while i < 256:
        if i > 0 and i % 16 == 0:
            result = result + "\n"
        result = result + color256(i) + "█" + reset()
        i = i + 1
    return result
