# Pure EL SVG Module - SVG generation without Python FFI

def _escape(s):
    r = replace(str(s), "&", "&amp;")
    r = replace(r, "<", "&lt;")
    r = replace(r, ">", "&gt;")
    r = replace(r, "\"", "&quot;")
    return r

def _attrs(a):
    r = ""
    for k in a:
        r = r + " " + str(k) + "=\"" + _escape(str(a[k])) + "\""
    return r

def svg(width, height, children=null, **kw):
    a = {"xmlns": "http://www.w3.org/2000/svg", "width": str(width), "height": str(height)}
    for k in kw:
        a[k] = kw[k]
    inner = ""
    if children != null:
        i = 0
        while i < len(children):
            inner = inner + "\n  " + children[i]
            i = i + 1
        inner = inner + "\n"
    return "<svg" + _attrs(a) + ">" + inner + "</svg>"

def rect(x, y, w, h, **kw):
    a = {"x": str(x), "y": str(y), "width": str(w), "height": str(h)}
    for k in kw:
        a[k] = kw[k]
    return "<rect" + _attrs(a) + " />"

def circle(cx, cy, r, **kw):
    a = {"cx": str(cx), "cy": str(cy), "r": str(r)}
    for k in kw:
        a[k] = kw[k]
    return "<circle" + _attrs(a) + " />"

def ellipse(cx, cy, rx, ry, **kw):
    a = {"cx": str(cx), "cy": str(cy), "rx": str(rx), "ry": str(ry)}
    for k in kw:
        a[k] = kw[k]
    return "<ellipse" + _attrs(a) + " />"

def line(x1, y1, x2, y2, **kw):
    a = {"x1": str(x1), "y1": str(y1), "x2": str(x2), "y2": str(y2)}
    for k in kw:
        a[k] = kw[k]
    return "<line" + _attrs(a) + " />"

def polyline(points, **kw):
    pts = []
    i = 0
    while i < len(points):
        pts = append(pts, str(points[i][0]) + "," + str(points[i][1]))
        i = i + 1
    a = {"points": join(" ", pts)}
    for k in kw:
        a[k] = kw[k]
    return "<polyline" + _attrs(a) + " />"

def text(x, y, content, **kw):
    a = {"x": str(x), "y": str(y)}
    for k in kw:
        a[k] = kw[k]
    return "<text" + _attrs(a) + ">" + _escape(content) + "</text>"

def group(children=null, **kw):
    a = {}
    for k in kw:
        a[k] = kw[k]
    inner = ""
    if children != null:
        i = 0
        while i < len(children):
            inner = inner + "\n  " + children[i]
            i = i + 1
        inner = inner + "\n"
    return "<g" + _attrs(a) + ">" + inner + "</g>"
