# Pure EL Rectangle Module

def _clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v

def rect(x, y, w, h):
    return {"x": int(x), "y": int(y), "width": int(w), "height": int(h)}

def contains(r, px, py):
    return px >= r["x"] and px < r["x"] + r["width"] and py >= r["y"] and py < r["y"] + r["height"]

def intersect(a, b):
    x1 = max(a["x"], b["x"])
    y1 = max(a["y"], b["y"])
    x2 = min(a["x"] + a["width"], b["x"] + b["width"])
    y2 = min(a["y"] + a["height"], b["y"] + b["height"])
    if x1 < x2 and y1 < y2:
        return rect(x1, y1, x2 - x1, y2 - y1)
    return null

def area(r):
    return r["width"] * r["height"]

def center(r):
    return [r["x"] + r["width"] // 2, r["y"] + r["height"] // 2]

def translate(r, dx, dy):
    return rect(r["x"] + int(dx), r["y"] + int(dy), r["width"], r["height"])
