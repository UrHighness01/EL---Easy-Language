# Pure EL Markdown to HTML Converter
# Converts Markdown text to HTML without Python dependencies
#
# Supports:
#   - Headers (h1-h6)
#   - Bold and italic (**text**, *text*)
#   - Inline code (`code`)
#   - Links [text](url)
#   - Images ![alt](url)
#   - Unordered lists (-, *, +)
#   - Ordered lists (1., 2.)
#   - Code blocks (```fenced```)
#   - Blockquotes (>)
#   - Horizontal rules (---, ***)
#   - Paragraphs
#   - Escaped characters

def _escape(text):
    result = text
    result = replace(result, "&", "&amp;")
    result = replace(result, "<", "&lt;")
    result = replace(result, ">", "&gt;")
    return result

def _escape_attr(text):
    result = text
    result = replace(result, "&", "&amp;")
    result = replace(result, "\"", "&quot;")
    result = replace(result, "<", "&lt;")
    result = replace(result, ">", "&gt;")
    return result


def _find_from(text, sub, start):
    rest = text[start:]
    idx = find(rest, sub)
    if idx < 0:
        return -1
    return start + idx


def _parse_inline(text):
    result = ""
    i = 0
    while i < len(text):
        ch = text[i]

        # Escaped character
        if ch == "\\":
            if i + 1 < len(text):
                result = result + text[i + 1]
                i = i + 2
                continue

        # Image ![alt](url)
        if ch == "!" and i + 1 < len(text) and text[i + 1] == "[":
            close_bracket = _find_from(text, "](", i + 2)
            if close_bracket > i:
                close_paren = _find_from(text, ")", close_bracket + 2)
                if close_paren > close_bracket:
                    alt_text = text[i + 2:close_bracket]
                    url = text[close_bracket + 2:close_paren]
                    result = result + "<img src=\"" + _escape_attr(url) + "\" alt=\"" + _escape_attr(alt_text) + "\" />"
                    i = close_paren + 1
                    continue

        # Link [text](url)
        if ch == "[":
            close_bracket = _find_from(text, "](", i + 1)
            if close_bracket > i:
                close_paren = _find_from(text, ")", close_bracket + 2)
                if close_paren > close_bracket:
                    link_text = text[i + 1:close_bracket]
                    url = text[close_bracket + 2:close_paren]
                    result = result + "<a href=\"" + _escape_attr(url) + "\">" + link_text + "</a>"
                    i = close_paren + 1
                    continue

        # Bold **text**
        if ch == "*" and i + 1 < len(text) and text[i + 1] == "*" and i + 2 < len(text) and text[i + 2] != " ":
            close = _find_from(text, "**", i + 2)
            if close > i:
                inner = _parse_inline(text[i + 2:close])
                result = result + "<strong>" + inner + "</strong>"
                i = close + 2
                continue

        # Italic *text*
        if ch == "*" and (i == 0 or text[i - 1] == " " or text[i - 1] == "\n"):
            close = _find_from(text, "*", i + 1)
            if close > i:
                inner = _parse_inline(text[i + 1:close])
                result = result + "<em>" + inner + "</em>"
                i = close + 1
                continue

        # Inline code `code`
        # Note: text passed to _parse_inline is already HTML-escaped by the
        # caller (render()), so code spans must not be escaped again here.
        if ch == "`":
            close = _find_from(text, "`", i + 1)
            if close > i:
                code_text = text[i + 1:close]
                result = result + "<code>" + code_text + "</code>"
                i = close + 1
                continue

        result = result + ch
        i = i + 1

    return result

def _is_header(line):
    if len(line) > 0 and line[0] == "#":
        i = 0
        while i < len(line) and line[i] == "#":
            i = i + 1
        if i <= 6 and i < len(line) and line[i] == " ":
            return i
    return 0

def _is_hr(line):
    s = strip(line)
    if s == "---" or s == "***" or s == "___":
        return true
    if s == "- - -" or s == "* * *" or s == "_ _ _":
        return true
    return false

def _is_blockquote(line):
    if len(line) > 0 and line[0] == ">":
        return true
    return false

def _is_code_fence(line):
    s = strip(line)
    if len(s) >= 3 and s[0:3] == "```":
        return true
    return false

def _is_unordered_list(line):
    s = strip(line)
    if len(s) >= 2:
        ch = s[0]
        if (ch == "-" or ch == "*" or ch == "+") and s[1] == " ":
            return true
    return false

def _is_ordered_list(line):
    s = strip(line)
    i = 0
    while i < len(s) and isdigit(s[i]):
        i = i + 1
    if i > 0 and i < len(s) and s[i] == "." and i + 1 < len(s) and s[i + 1] == " ":
        return true
    return false

def render(text):
    html_lines = []
    lines = splitlines(text)
    in_code_block = false
    code_content = ""
    list_type = null
    in_list = false

    i = 0
    while i < len(lines):
        line = lines[i]

        # Code block
        if _is_code_fence(line) and not in_code_block:
            in_code_block = true
            code_content = ""
            i = i + 1
            continue
        elif _is_code_fence(line) and in_code_block:
            html_lines = append(html_lines, "<pre><code>" + _escape(code_content) + "</code></pre>")
            in_code_block = false
            i = i + 1
            continue
        elif in_code_block:
            if code_content != "":
                code_content = code_content + "\n"
            code_content = code_content + line
            i = i + 1
            continue

        # Blank line
        if strip(line) == "":
            if in_list:
                html_lines = append(html_lines, "</" + list_type + ">")
                in_list = false
                list_type = null
            i = i + 1
            continue

        # Horizontal rule
        if _is_hr(line):
            if in_list:
                html_lines = append(html_lines, "</" + list_type + ">")
                in_list = false
                list_type = null
            html_lines = append(html_lines, "<hr />")
            i = i + 1
            continue

        # Header
        level = _is_header(line)
        if level > 0:
            if in_list:
                html_lines = append(html_lines, "</" + list_type + ">")
                in_list = false
                list_type = null
            content = _escape(strip(line[level + 1:]))
            html_lines = append(html_lines, "<h" + str(level) + ">" + _parse_inline(content) + "</h" + str(level) + ">")
            i = i + 1
            continue

        # Blockquote
        if _is_blockquote(line):
            if in_list:
                html_lines = append(html_lines, "</" + list_type + ">")
                in_list = false
                list_type = null
            bq_text = _escape(strip(line[1:]))
            html_lines = append(html_lines, "<blockquote><p>" + _parse_inline(bq_text) + "</p></blockquote>")
            i = i + 1
            continue

        # Unordered list
        if _is_unordered_list(line):
            if not in_list or list_type != "ul":
                if in_list:
                    html_lines = append(html_lines, "</" + list_type + ">")
                html_lines = append(html_lines, "<ul>")
                in_list = true
                list_type = "ul"
            item_text = _escape(strip(line[2:]))
            html_lines = append(html_lines, "  <li>" + _parse_inline(item_text) + "</li>")
            i = i + 1
            continue

        # Ordered list
        if _is_ordered_list(line):
            if not in_list or list_type != "ol":
                if in_list:
                    html_lines = append(html_lines, "</" + list_type + ">")
                html_lines = append(html_lines, "<ol>")
                in_list = true
                list_type = "ol"
            dot_pos = find(line, ".")
            item_text = _escape(strip(line[dot_pos + 1:]))
            html_lines = append(html_lines, "  <li>" + _parse_inline(item_text) + "</li>")
            i = i + 1
            continue

        # Paragraph
        if in_list:
            html_lines = append(html_lines, "</" + list_type + ">")
            in_list = false
            list_type = null
        html_lines = append(html_lines, "<p>" + _parse_inline(_escape(strip(line))) + "</p>")
        i = i + 1

    if in_code_block:
        html_lines = append(html_lines, "<pre><code>" + _escape(code_content) + "</code></pre>")

    if in_list:
        html_lines = append(html_lines, "</" + list_type + ">")

    return join("\n", html_lines)
