# markdown_to_html.el — Markdown to HTML converter written entirely in EL
# Demonstrates: regex, argparse, pathlib, sys
# Supports: headers, bold, italic, code, links, lists, blockquotes, horizontal rules
#
# Usage:
#   el markdown_to_html.el --input README.md --output index.html
#   el markdown_to_html.el --input README.md --stdout

import regex
import argparse
import pathlib
import sys

# ---------------------------------------------------------------------------
# Inline element processing (bold, italic, code, links)
# ---------------------------------------------------------------------------

def process_inline(text):
    # Escape HTML special chars first
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")

    # Inline code: `code`
    result = ""
    i = 0
    n = len(text)
    while i < n:
        if text[i] == "`":
            j = i + 1
            while j < n and text[j] != "`":
                j = j + 1
            code = text[i+1:j]
            result = result + "<code>" + code + "</code>"
            i = j + 1
        else:
            result = result + text[i]
            i = i + 1
    text = result

    # Bold: **text**
    text = regex.sub("\\*\\*([^*]+)\\*\\*", "<strong>\\1</strong>", text)
    # Italic: *text* (single star)
    text = regex.sub("\\*([^*]+)\\*", "<em>\\1</em>", text)
    # Bold alternate: __text__
    text = regex.sub("__([^_]+)__", "<strong>\\1</strong>", text)
    # Italic alternate: _text_
    text = regex.sub("_([^_]+)_", "<em>\\1</em>", text)

    # Links: [text](url)
    text = regex.sub("\\[([^\\]]+)\\]\\(([^)]+)\\)", "<a href=\"\\2\">\\1</a>", text)
    # Images: ![alt](url)
    text = regex.sub("!\\[([^\\]]+)\\]\\(([^)]+)\\)", "<img src=\"\\2\" alt=\"\\1\">", text)
    # Strikethrough: ~~text~~
    text = regex.sub("~~([^~]+)~~", "<del>\\1</del>", text)

    return text

# ---------------------------------------------------------------------------
# Block-level processing
# ---------------------------------------------------------------------------

def is_header(line):
    return line[0:1] == "#"

def get_header_level(line):
    level = 0
    while level < len(line) and line[level] == "#":
        level = level + 1
    return level

def parse_header(line):
    level = get_header_level(line)
    text = line[level:].strip()
    return {"type": "header", "level": level, "text": text}

def is_horizontal_rule(line):
    stripped = line.strip()
    if len(stripped) < 3:
        return false
    ch = stripped[0]
    if ch not in ["-", "*", "_"]:
        return false
    for c in stripped:
        if c != ch and c != " ":
            return false
    return true

def is_blockquote(line):
    return line[0:1] == ">"

def is_unordered_list_item(line):
    stripped = line.lstrip()
    return stripped[0:2] in ["- ", "* ", "+ "]

def is_ordered_list_item(line):
    m = regex.rematch("[0-9]+\\. ", line.lstrip())
    return m != null

def is_code_fence(line):
    stripped = line.strip()
    return stripped[0:3] == "```" or stripped[0:3] == "~~~"

def get_list_content(line):
    stripped = line.lstrip()
    if stripped[0:2] in ["- ", "* ", "+ "]:
        return stripped[2:]
    # Ordered list
    dot_idx = stripped.find(". ")
    if dot_idx > 0:
        return stripped[dot_idx+2:]
    return stripped

def count_indent(line):
    n = 0
    for ch in line:
        if ch == " ":
            n = n + 1
        elif ch == "\t":
            n = n + 4
        else:
            break
    return n

# ---------------------------------------------------------------------------
# Table parsing (basic GFM tables)
# ---------------------------------------------------------------------------

def is_table_separator(line):
    stripped = line.strip()
    if "|" not in stripped:
        return false
    for ch in stripped:
        if ch not in ["|", "-", ":", " "]:
            return false
    return true

def parse_table_row(line):
    cells = line.strip().strip("|").split("|")
    result = []
    for cell in cells:
        result = result + [cell.strip()]
    return result

# ---------------------------------------------------------------------------
# Main parser
# ---------------------------------------------------------------------------

def parse_markdown(text):
    lines = text.split("\n")
    blocks = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]

        # Code fence
        if is_code_fence(line):
            fence = line.strip()
            lang = fence[3:].strip()
            i = i + 1
            code_lines = []
            while i < n and not is_code_fence(lines[i]):
                code_lines = code_lines + [lines[i]]
                i = i + 1
            blocks = blocks + [{"type": "code_block", "lang": lang, "content": code_lines.join("\n")}]
            i = i + 1
            continue

        # Horizontal rule
        if is_horizontal_rule(line):
            blocks = blocks + [{"type": "hr"}]
            i = i + 1
            continue

        # Header
        if is_header(line):
            h = parse_header(line)
            blocks = blocks + [h]
            i = i + 1
            continue

        # Blockquote
        if is_blockquote(line):
            quote_lines = []
            while i < n and is_blockquote(lines[i]):
                quote_lines = quote_lines + [lines[i][1:].strip()]
                i = i + 1
            blocks = blocks + [{"type": "blockquote", "lines": quote_lines}]
            continue

        # Unordered list
        if is_unordered_list_item(line):
            items = []
            while i < n and (is_unordered_list_item(lines[i]) or (len(lines[i]) > 0 and lines[i][0] == " ")):
                if is_unordered_list_item(lines[i]):
                    items = items + [get_list_content(lines[i])]
                i = i + 1
            blocks = blocks + [{"type": "ul", "items": items}]
            continue

        # Ordered list
        if is_ordered_list_item(line):
            items = []
            while i < n and (is_ordered_list_item(lines[i]) or (len(lines[i]) > 0 and lines[i][0] == " ")):
                if is_ordered_list_item(lines[i]):
                    items = items + [get_list_content(lines[i])]
                i = i + 1
            blocks = blocks + [{"type": "ol", "items": items}]
            continue

        # Empty line
        if line.strip() == "":
            i = i + 1
            continue

        # Check for table (header | separator | rows)
        if "|" in line and i + 1 < n and is_table_separator(lines[i+1]):
            headers = parse_table_row(line)
            i = i + 2  # skip separator
            rows = []
            while i < n and "|" in lines[i] and not is_table_separator(lines[i]):
                rows = rows + [parse_table_row(lines[i])]
                i = i + 1
            blocks = blocks + [{"type": "table", "headers": headers, "rows": rows}]
            continue

        # Paragraph: accumulate until blank line or block element
        para_lines = []
        while i < n and lines[i].strip() != "" and not is_header(lines[i]) and not is_horizontal_rule(lines[i]) and not is_code_fence(lines[i]) and not is_blockquote(lines[i]):
            para_lines = para_lines + [lines[i]]
            i = i + 1
        if len(para_lines) > 0:
            text_content = para_lines.join(" ")
            blocks = blocks + [{"type": "paragraph", "text": text_content}]

    return blocks

# ---------------------------------------------------------------------------
# HTML generation
# ---------------------------------------------------------------------------

def blocks_to_html(blocks, title):
    html = "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n"
    html = html + "<meta charset=\"UTF-8\">\n"
    html = html + "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n"
    html = html + "<title>" + title + "</title>\n"
    html = html + "<style>\n"
    html = html + "body { max-width: 800px; margin: 0 auto; padding: 20px; font-family: -apple-system, sans-serif; line-height: 1.6; }\n"
    html = html + "pre { background: #f4f4f4; padding: 1em; border-radius: 4px; overflow-x: auto; }\n"
    html = html + "code { background: #f4f4f4; padding: 2px 4px; border-radius: 2px; font-family: monospace; }\n"
    html = html + "pre code { background: none; padding: 0; }\n"
    html = html + "blockquote { border-left: 4px solid #ddd; margin-left: 0; padding-left: 1em; color: #666; }\n"
    html = html + "table { border-collapse: collapse; width: 100%; }\n"
    html = html + "th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }\n"
    html = html + "th { background: #f4f4f4; }\n"
    html = html + "hr { border: none; border-top: 1px solid #eee; }\n"
    html = html + "img { max-width: 100%; }\n"
    html = html + "a { color: #0070f3; }\n"
    html = html + "</style>\n</head>\n<body>\n"

    for block in blocks:
        t = block["type"]
        if t == "header":
            level = str(block["level"])
            text = process_inline(block["text"])
            # Generate id for anchor linking
            anchor_id = block["text"].lower().replace(" ", "-")
            anchor_id = regex.sub("[^a-z0-9-]", "", anchor_id)
            html = html + "<h" + level + " id=\"" + anchor_id + "\">" + text + "</h" + level + ">\n"
        elif t == "paragraph":
            text = process_inline(block["text"])
            html = html + "<p>" + text + "</p>\n"
        elif t == "code_block":
            lang = block["lang"]
            code = block["content"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            lang_class = ""
            if len(lang) > 0:
                lang_class = " class=\"language-" + lang + "\""
            html = html + "<pre><code" + lang_class + ">" + code + "</code></pre>\n"
        elif t == "blockquote":
            inner = block["lines"].join("\n")
            html = html + "<blockquote>" + process_inline(inner) + "</blockquote>\n"
        elif t == "ul":
            html = html + "<ul>\n"
            for item in block["items"]:
                html = html + "  <li>" + process_inline(item) + "</li>\n"
            html = html + "</ul>\n"
        elif t == "ol":
            html = html + "<ol>\n"
            for item in block["items"]:
                html = html + "  <li>" + process_inline(item) + "</li>\n"
            html = html + "</ol>\n"
        elif t == "hr":
            html = html + "<hr>\n"
        elif t == "table":
            html = html + "<table>\n<thead>\n<tr>\n"
            for h in block["headers"]:
                html = html + "  <th>" + process_inline(h) + "</th>\n"
            html = html + "</tr>\n</thead>\n<tbody>\n"
            for row in block["rows"]:
                html = html + "<tr>\n"
                for cell in row:
                    html = html + "  <td>" + process_inline(cell) + "</td>\n"
                html = html + "</tr>\n"
            html = html + "</tbody>\n</table>\n"

    html = html + "</body>\n</html>"
    return html

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("md2html", "EL Markdown to HTML converter")
    argparse.add_argument(parser, "--input", required=true, help="Input Markdown file")
    argparse.add_argument(parser, "--output", help="Output HTML file (default: same name with .html)")
    argparse.add_argument(parser, "--title", help="HTML page title (default: filename)")
    argparse.add_flag(parser, "--stdout", help="Print HTML to stdout instead of writing file")

    args = argparse.parse_args(parser)
    input_file = argparse.get(args, "input")
    output_file = argparse.get(args, "output")
    title = argparse.get(args, "title")
    to_stdout = argparse.get(args, "stdout", false)

    if not pathlib.exists(input_file):
        print("Error: file not found: " + input_file)
        return

    md_text = pathlib.read_text(input_file)
    if md_text == null:
        print("Error: could not read file: " + input_file)
        return

    if title == null:
        # Extract title from first H1 or use filename
        first_h1 = regex.search("^# (.+)", md_text)
        if first_h1 != null:
            title = first_h1["matched_text"]
        else:
            title = input_file

    blocks = parse_markdown(md_text)
    html = blocks_to_html(blocks, title)

    if to_stdout:
        print(html)
        return

    if output_file == null:
        # Replace .md extension with .html
        if input_file.endswith(".md"):
            output_file = input_file[0:len(input_file)-3] + ".html"
        elif input_file.endswith(".markdown"):
            output_file = input_file[0:len(input_file)-9] + ".html"
        else:
            output_file = input_file + ".html"

    pathlib.write_text(output_file, html)
    print("Written to: " + output_file)

main()
