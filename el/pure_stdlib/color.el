# Pure EL Color Module - color conversion utilities

def rgb_to_hex(r, g, b):
    digits = "0123456789abcdef"
    return "#" + digits[int(r) // 16] + digits[int(r) % 16] + digits[int(g) // 16] + digits[int(g) % 16] + digits[int(b) // 16] + digits[int(b) % 16]

def hex_to_rgb(hex_color):
    s = str(hex_color)
    if s[0] == "#":
        s = s[1:]
    if len(s) != 6:
        return [0, 0, 0]
    r = int(s[0:2], 16)
    g = int(s[2:4], 16)
    b = int(s[4:6], 16)
    return [r, g, b]

def rgb_to_hsl(r, g, b):
    rn = float(r) / 255.0
    gn = float(g) / 255.0
    bn = float(b) / 255.0
    mx = max(rn, gn, bn)
    mn = min(rn, gn, bn)
    d = mx - mn
    if mx == mn:
        h = 0.0
    elif mx == rn:
        h = 60.0 * (((gn - bn) / d) % 6)
    elif mx == gn:
        h = 60.0 * (((bn - rn) / d) + 2)
    else:
        h = 60.0 * (((rn - gn) / d) + 4)
    l = (mx + mn) / 2.0
    if d == 0:
        s = 0.0
    else:
        s = d / (1.0 - abs(2.0 * l - 1.0))
    return [h, s * 100.0, l * 100.0]

def hsl_to_rgb(h, s, l):
    hn = float(h) / 360.0
    sn = float(s) / 100.0
    ln = float(l) / 100.0
    if sn == 0:
        return [int(ln * 255), int(ln * 255), int(ln * 255)]
    def hue_to_rgb(p, q, t):
        if t < 0: t = t + 1
        if t > 1: t = t - 1
        if t < 1.0/6.0: return p + (q - p) * 6.0 * t
        if t < 1.0/2.0: return q
        if t < 2.0/3.0: return p + (q - p) * (2.0/3.0 - t) * 6.0
        return p
    q = ln * (1.0 + sn) if ln < 0.5 else ln + sn - ln * sn
    p = 2.0 * ln - q
    r = hue_to_rgb(p, q, hn + 1.0/3.0)
    g = hue_to_rgb(p, q, hn)
    b = hue_to_rgb(p, q, hn - 1.0/3.0)
    return [int(r * 255), int(g * 255), int(b * 255)]
