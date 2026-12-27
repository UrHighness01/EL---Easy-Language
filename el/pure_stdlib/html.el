# EL HTML Generator
# A pure-EL HTML templating library
#
# Usage:
#   import html_generator
#   doc = html_generator.html([
#     html_generator.head([html_generator.title("My Page")]),
#     html_generator.body([html_generator.h1("Hello"), html_generator.p("World")])
#   ])
#   print(html_generator.doctype() + doc)

def _escape(text):
    s = str(text)
    s = replace(s, "&", "&amp;")
    s = replace(s, "<", "&lt;")
    s = replace(s, ">", "&gt;")
    s = replace(s, "\"", "&quot;")
    s = replace(s, "'", "&#39;")
    return s

def _tag(name, content, attrs):
    attr_str = ""
    if attrs != null:
        keys_list = keys(attrs)
        i = 0
        while i < len(keys_list):
            k = keys_list[i]
            v = attrs[k]
            attr_str = attr_str + " " + k + "=\"" + _escape(v) + "\""
            i = i + 1

    if content == null or content == "":
        return "<" + name + attr_str + " />"
    return "<" + name + attr_str + ">" + content + "</" + name + ">"

def _tag_list(name, children, attrs):
    attr_str = ""
    if attrs != null:
        keys_list = keys(attrs)
        i = 0
        while i < len(keys_list):
            k = keys_list[i]
            v = attrs[k]
            attr_str = attr_str + " " + k + "=\"" + _escape(v) + "\""
            i = i + 1

    result = "<" + name + attr_str + ">\n"
    i = 0
    while i < len(children):
        result = result + "  " + children[i] + "\n"
        i = i + 1
    result = result + "</" + name + ">"
    return result

def doctype():
    return "<!DOCTYPE html>\n"

def html(children, attrs=null):
    return _tag_list("html", children, attrs)

def head(children, attrs=null):
    return _tag_list("head", children, attrs)

def body(children, attrs=null):
    return _tag_list("body", children, attrs)

def title(content):
    return _tag("title", _escape(content), null)

def h1(content, attrs=null):
    return _tag("h1", _escape(content), attrs)

def h2(content, attrs=null):
    return _tag("h2", _escape(content), attrs)

def h3(content, attrs=null):
    return _tag("h3", _escape(content), attrs)

def p(content, attrs=null):
    return _tag("p", _escape(content), attrs)

def a(href, content, attrs=null):
    merged = {"href": href}
    if attrs != null:
        for k in keys(attrs):
            merged[k] = attrs[k]
    return _tag("a", _escape(content), merged)

def img(src, alt="", attrs=null):
    merged = {"src": src, "alt": alt}
    if attrs != null:
        for k in keys(attrs):
            merged[k] = attrs[k]
    return _tag("img", null, merged)

def ul(items, attrs=null):
    li_items = []
    i = 0
    while i < len(items):
        li_items = append(li_items, _tag("li", _escape(items[i]), null))
        i = i + 1
    return _tag_list("ul", li_items, attrs)

def ol(items, attrs=null):
    li_items = []
    i = 0
    while i < len(items):
        li_items = append(li_items, _tag("li", _escape(items[i]), null))
        i = i + 1
    return _tag_list("ol", li_items, attrs)

def table(rows, headers=null, attrs=null):
    result = "<table"
    if attrs != null:
        for k in keys(attrs):
            result = result + " " + k + "=\"" + _escape(attrs[k]) + "\""
    result = result + ">\n"

    if headers != null:
        result = result + "  <thead>\n    <tr>\n"
        i = 0
        while i < len(headers):
            result = result + "      <th>" + _escape(headers[i]) + "</th>\n"
            i = i + 1
        result = result + "    </tr>\n  </thead>\n"

    result = result + "  <tbody>\n"
    i = 0
    while i < len(rows):
        result = result + "    <tr>\n"
        j = 0
        while j < len(rows[i]):
            result = result + "      <td>" + _escape(rows[i][j]) + "</td>\n"
            j = j + 1
        result = result + "    </tr>\n"
        i = i + 1
    result = result + "  </tbody>\n</table>"
    return result

def div(content, attrs=null):
    return _tag("div", _escape(content), attrs)

def span(content, attrs=null):
    return _tag("span", _escape(content), attrs)

def br():
    return _tag("br", null, null)

def hr():
    return _tag("hr", null, null)

def b(content):
    return _tag("b", _escape(content), null)

def i(content):
    return _tag("i", _escape(content), null)

def code(content):
    return _tag("code", _escape(content), null)

def pre(content):
    return _tag("pre", _escape(content), null)

def meta(charset="utf-8"):
    return _tag("meta", null, {"charset": charset})

def link_css(href):
    return "<link rel=\"stylesheet\" href=\"" + _escape(href) + "\" />"

def script_src(src):
    return "<script src=\"" + _escape(src) + "\"></script>"

def style(content):
    return _tag("style", content, null)

def comment(text):
    return "<!-- " + text + " -->"

# Real Python's html.escape()/html.unescape() - distinct from the
# templating helpers above, but exported from the same `html` module
# name since that's what `import html` resolves to here.
def escape(s, quote=true):
    s = str(s)
    s = replace(s, "&", "&amp;")
    s = replace(s, "<", "&lt;")
    s = replace(s, ">", "&gt;")
    if quote:
        s = replace(s, "\"", "&quot;")
        s = replace(s, "'", "&#x27;")
    return s

_UNESCAPE_ENTITIES = {
    "&amp;": "&", "&lt;": "<", "&gt;": ">",
    "&quot;": "\"", "&#39;": "'", "&#x27;": "'", "&apos;": "'",
    "&nbsp;": "\u00a0",
}

def unescape(s):
    s = str(s)
    # Single left-to-right pass handling named entities (including
    # &amp;) and numeric character references together. Doing this in
    # separate passes - named entities first, then numeric refs, then
    # a final &amp; replace - is wrong: decoding a numeric reference
    # like "&#38;amp;" produces the literal text "&amp;" mid-string,
    # and a later pass would wrongly re-interpret that newly-created
    # text as an entity too, double-unescaping it (CPython's
    # html.unescape only unescapes entities present in the original
    # text, never ones formed by decoding another entity).
    result = ""
    i = 0
    n = len(s)
    while i < n:
        if s[i] == "&":
            matched = false
            for entity in ["&amp;", "&lt;", "&gt;", "&quot;", "&#39;", "&#x27;", "&apos;", "&nbsp;"]:
                elen = len(entity)
                if s[i:i + elen] == entity:
                    result = result + _UNESCAPE_ENTITIES[entity]
                    i = i + elen
                    matched = true
                    break
            if matched:
                continue
            if i + 1 < n and s[i + 1] == "#":
                end = s.find(";", i)
                if end > i:
                    code_str = s[i + 2:end]
                    try:
                        if len(code_str) > 0 and (code_str[0] == "x" or code_str[0] == "X"):
                            code = int(code_str[1:], 16)
                        else:
                            code = int(code_str)
                        result = result + chr(code)
                        i = end + 1
                        continue
                    except ValueError:
                        pass
        result = result + s[i]
        i = i + 1
    return result
