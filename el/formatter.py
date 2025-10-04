from __future__ import annotations

import re


def _convert_leading_tabs(line: str, tab_width: int = 4) -> str:
    i = 0
    while i < len(line) and line[i] in ('\t', ' '):
        i += 1
    indent = line[:i]
    rest = line[i:]
    # Replace each tab with tab_width spaces; collapse mixed spaces+tabs deterministically
    expanded = ''
    for ch in indent:
        if ch == '\t':
            expanded += ' ' * tab_width
        else:
            expanded += ch
    return expanded + rest


def format_source(src: str, *, tab_width: int = 4, ensure_final_newline: bool = True, max_trailing_blank_lines: int | None = None) -> str:
    # Normalize line endings to \n
    text = src.replace('\r\n', '\n').replace('\r', '\n')
    lines = text.split('\n')
    out_lines: list[str] = []
    for line in lines:
        # Convert leading tabs to spaces
        line = _convert_leading_tabs(line, tab_width)
        # Trim trailing whitespace
        line = re.sub(r"[\t\x20]+$", "", line)
        out_lines.append(line)
    out = "\n".join(out_lines)
    # Ensure trailing newline policy
    if ensure_final_newline:
        # Remove all trailing newlines then enforce policy
        out = re.sub(r"\n+$", "", out)
        if max_trailing_blank_lines is not None:
            # Exactly 1 + cap newlines
            cap = max(0, int(max_trailing_blank_lines))
            out += "\n" * (1 + cap)
        else:
            # Backward compatible behavior: preserve double newline if the input had exactly two
            m = re.search(r"\n+$", text)
            trailing = len(m.group(0)) if m else 0
            if trailing == 2:
                out += "\n\n"
            else:
                out += "\n"
    return out
