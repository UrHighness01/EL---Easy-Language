# Pure EL XML Module
# Basic XML parsing and generation without Python FFI

def _escape(s):
    r = str(s)
    r = replace(r, "&", "&amp;")
    r = replace(r, "<", "&lt;")
    r = replace(r, ">", "&gt;")
    r = replace(r, "\"", "&quot;")
    return r

def _unescape(s):
    # Inverse of _escape(). Decode &amp; last so a decoded "&" from an
    # earlier entity (e.g. "&amp;lt;" -> "&lt;") doesn't get mistaken
    # for the start of a fresh entity reference.
    r = str(s)
    r = replace(r, "&lt;", "<")
    r = replace(r, "&gt;", ">")
    r = replace(r, "&quot;", "\"")
    r = replace(r, "&apos;", "'")
    r = replace(r, "&amp;", "&")
    return r

def _parse_attr(text, pos):
    pos = _skip_ws(text, pos)
    if pos >= len(text) or text[pos] != "\"":
        return [null, pos]
    pos = pos + 1
    val = ""
    while pos < len(text) and text[pos] != "\"":
        ch = text[pos]
        if ch == "\\":
            pos = pos + 1
            if pos < len(text):
                val = val + text[pos]
        else:
            val = val + ch
        pos = pos + 1
    if pos < len(text):
        pos = pos + 1
    return [val, pos]

def _skip_ws(text, pos):
    while pos < len(text):
        ch = text[pos]
        if ch == " " or ch == "\t" or ch == "\n" or ch == "\r":
            pos = pos + 1
        else:
            break
    return pos

def element(name, attrs=null):
    e = {}
    e["name"] = str(name)
    e["attrs"] = {}
    e["children"] = []
    e["text"] = ""
    if attrs != null:
        for k in attrs:
            e["attrs"][k] = attrs[k]
    return e

def tostring(elem):
    name = elem["name"]
    attr_str = ""
    akeys = keys(elem["attrs"])
    i = 0
    while i < len(akeys):
        k = akeys[i]
        v = elem["attrs"][k]
        attr_str = attr_str + " " + k + "=\"" + _escape(v) + "\""
        i = i + 1

    if len(elem["children"]) == 0 and elem["text"] == "":
        return "<" + name + attr_str + " />"

    result = "<" + name + attr_str + ">"
    if elem["text"] != "":
        result = result + _escape(elem["text"])
    i = 0
    while i < len(elem["children"]):
        result = result + tostring(elem["children"][i])
        i = i + 1
    result = result + "</" + name + ">"
    return result

def set_text(elem, text):
    elem["text"] = str(text)

def add_child(elem, child):
    elem["children"] = append(elem["children"], child)

def get(name, elem):
    if elem["name"] == name:
        return elem
    i = 0
    while i < len(elem["children"]):
        found = get(name, elem["children"][i])
        if found != null:
            return found
        i = i + 1
    return null

def findall(name, elem):
    results = []
    i = 0
    while i < len(elem["children"]):
        child = elem["children"][i]
        if child["name"] == name:
            results = append(results, child)
        i = i + 1
    return results

def get_text(elem):
    return elem["text"]

def get_attr(elem, name, default=null):
    if name in elem["attrs"]:
        return elem["attrs"][name]
    return default

def set_attr(elem, name, value):
    elem["attrs"][name] = str(value)

def children(elem):
    return elem["children"]

def parse(xml_text):
    text = str(xml_text)
    pos = 0
    pos = _skip_prolog(text, pos)
    result = _parse_element(text, pos)
    if result[0] != null:
        return result[0]
    return null

def _skip_prolog(text, pos):
    # Skip any leading XML declaration (<?xml ... ?>), comments
    # (<!-- ... -->) and whitespace that precede the root element, so
    # real-world documents (which almost always start with an XML
    # declaration) can be parsed instead of being misread as a
    # top-level "?xml" / "!--" element.
    while true:
        pos = _skip_ws(text, pos)
        if pos + 1 < len(text) and text[pos] == "<" and text[pos + 1] == "?":
            rel = find(text[pos:], "?>")
            if rel == -1:
                return pos
            pos = pos + rel + 2
        elif pos + 3 < len(text) and text[pos:pos + 4] == "<!--":
            rel = find(text[pos:], "-->")
            if rel == -1:
                return pos
            pos = pos + rel + 3
        else:
            return pos

def _parse_element(text, pos):
    pos = _skip_ws(text, pos)

    if pos >= len(text) or text[pos] != "<":
        return [null, pos]

    pos = pos + 1

    if pos < len(text) and text[pos] == "/":
        return [null, pos]

    # Parse tag name
    start = pos
    while pos < len(text) and text[pos] != " " and text[pos] != ">" and text[pos] != "/" and text[pos] != "\n" and text[pos] != "\t":
        pos = pos + 1
    tag_name = text[start:pos]

    elem = {}
    elem["name"] = tag_name
    elem["attrs"] = {}
    elem["children"] = []
    elem["text"] = ""

    # Parse attributes
    while pos < len(text):
        pos = _skip_ws(text, pos)
        if pos >= len(text):
            break
        if text[pos] == ">" or (text[pos] == "/" and pos + 1 < len(text) and text[pos + 1] == ">"):
            break
        if text[pos] == "/":
            pos = pos + 1
            break

        # Attribute name
        a_start = pos
        while pos < len(text) and text[pos] != "=" and text[pos] != " " and text[pos] != ">":
            pos = pos + 1
        attr_name = text[a_start:pos]

        if pos < len(text) and text[pos] == "=":
            pos = pos + 1
            val_result = _parse_attr(text, pos)
            if val_result[0] != null:
                elem["attrs"][attr_name] = _unescape(val_result[0])
                pos = val_result[1]

    # Self-closing tag
    if pos < len(text) and text[pos] == "/":
        if pos + 1 < len(text) and text[pos + 1] == ">":
            return [elem, pos + 2]

    if pos < len(text) and text[pos] == ">":
        pos = pos + 1
    else:
        return [null, pos]

    # Parse children / text content
    while pos < len(text):
        if text[pos] == "<":
            if pos + 1 < len(text) and text[pos + 1] == "/":
                # Closing tag
                end_start = pos + 2
                end_pos = end_start
                while end_pos < len(text) and text[end_pos] != ">":
                    end_pos = end_pos + 1
                close_name = text[end_start:end_pos]
                if close_name == tag_name and end_pos < len(text):
                    return [elem, end_pos + 1]
                return [null, pos]
            else:
                child_result = _parse_element(text, pos)
                if child_result[0] != null:
                    elem["children"] = append(elem["children"], child_result[0])
                    pos = child_result[1]
                else:
                    pos = pos + 1
        else:
            # Text content
            t_start = pos
            while pos < len(text) and text[pos] != "<":
                pos = pos + 1
            t = text[t_start:pos]
            t = strip(t)
            if t != "":
                t = _unescape(t)
                if elem["text"] != "":
                    elem["text"] = elem["text"] + t
                else:
                    elem["text"] = t

    return [elem, pos]
