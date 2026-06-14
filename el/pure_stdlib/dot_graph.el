# Pure EL DOT Module — Graphviz DOT language generation

def graph(name="G", directed=false):
    g = {"name": str(name), "directed": bool(directed), "nodes": [], "edges": [], "attrs": {}}
    return g

def node(g, name, **kw):
    n = {"name": str(name), "attrs": {}}
    for k in kw:
        n["attrs"][k] = kw[k]
    g["nodes"] = append(g["nodes"], n)

def edge(g, a, b, **kw):
    e = {"from": str(a), "to": str(b), "attrs": {}}
    for k in kw:
        e["attrs"][k] = kw[k]
    g["edges"] = append(g["edges"], e)

def _fmt_attrs(attrs):
    if len(attrs) == 0:
        return ""
    parts = []
    for k in attrs:
        parts = append(parts, str(k) + "=\"" + str(attrs[k]) + "\"")
    return " [" + join(parts, ", ") + "]"

def render(g):
    lines = []
    if g["directed"]:
        append(lines, "digraph " + g["name"] + " {")
    else:
        append(lines, "graph " + g["name"] + " {")
    sep = " -> " if g["directed"] else " -- "
    for n in g["nodes"]:
        a = _fmt_attrs(n["attrs"])
        append(lines, "  " + n["name"] + a + ";")
    for e in g["edges"]:
        a = _fmt_attrs(e["attrs"])
        append(lines, "  " + e["from"] + sep + e["to"] + a + ";")
    append(lines, "}")
    return join("\n", lines)
