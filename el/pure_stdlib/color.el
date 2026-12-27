# Pure EL Color Module — color conversion utilities

def rgb_to_hex(r, g, b):
    digits = "0123456789abcdef"
    return "#" + digits[int(r) // 16] + digits[int(r) % 16] + digits[int(g) // 16] + digits[int(g) % 16] + digits[int(b) // 16] + digits[int(b) % 16]

def hex_to_rgb(hex_color):
    s = str(hex_color)
    if s[0] == "#":
        s = s[1:]
    if len(s) == 3:
        s = s[0] + s[0] + s[1] + s[1] + s[2] + s[2]
    if len(s) != 6:
        return [0, 0, 0]
    r = int(s[0:2], 16)
    g = int(s[2:4], 16)
    b = int(s[4:6], 16)
    return [r, g, b]

def _hue_to_rgb(p, q, t):
    t2 = t
    if t2 < 0:
        t2 = t2 + 1
    if t2 > 1:
        t2 = t2 - 1
    if t2 < 1.0 / 6.0:
        return p + (q - p) * 6.0 * t2
    if t2 < 1.0 / 2.0:
        return q
    if t2 < 2.0 / 3.0:
        return p + (q - p) * (2.0 / 3.0 - t2) * 6.0
    return p

def hsl_to_rgb(h, s, l):
    hn = float(h) / 360.0
    sn = float(s) / 100.0
    ln = float(l) / 100.0
    if sn == 0:
        return [int(ln * 255), int(ln * 255), int(ln * 255)]
    if ln < 0.5:
        q = ln * (1.0 + sn)
    else:
        q = ln + sn - ln * sn
    p = 2.0 * ln - q
    r = int(_hue_to_rgb(p, q, hn + 1.0 / 3.0) * 255)
    g = int(_hue_to_rgb(p, q, hn) * 255)
    b = int(_hue_to_rgb(p, q, hn - 1.0 / 3.0) * 255)
    return [r, g, b]

def named_color(name):
    colors = {"red": [255, 0, 0], "green": [0, 128, 0], "blue": [0, 0, 255]}
    if name in colors:
        return colors[name]
    return null

def is_dark(r, g, b):
    return (0.299 * r + 0.587 * g + 0.114 * b) < 128
