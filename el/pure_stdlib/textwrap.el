# Pure EL Textwrap Module - text wrapping and formatting

def wrap(text, width=70):
    s = str(text)
    w = int(width)
    # Use whitespace-collapsing split() (not split(s, " ")) so runs of
    # multiple spaces/tabs/newlines between words collapse to a single
    # separator, matching real Python's default whitespace normalization -
    # split(s, " ") instead produced empty "words" for each extra space,
    # which accumulated as ragged trailing spaces on wrapped lines.
    words = s.split()
    lines = []
    current = ""
    i = 0
    while i < len(words):
        word = words[i]
        if current == "":
            current = word
        elif len(current) + 1 + len(word) <= w:
            current = current + " " + word
        else:
            lines = append(lines, current)
            current = word
        i = i + 1
    if current != "":
        lines = append(lines, current)
    return lines

def fill(text, width=70):
    return join("\n", wrap(text, width))

_module_wrap = wrap
_module_fill = fill

class TextWrapper:
    # OOP wrapper matching real Python's textwrap.TextWrapper for the
    # common "configure once, wrap/fill many times" usage - only width
    # is actually applied (same scope as the plain wrap()/fill()
    # functions above); the other constructor kwargs real Python's
    # TextWrapper accepts are accepted here too but not enforced, same
    # "kwargs not enforced" pattern used elsewhere in this codebase
    # (dataclasses.field()'s kw_only, etc.) rather than raising on them.
    def __init__(width=70, **kwargs):
        self.width = width

    def wrap(text):
        return _module_wrap(text, self.width)

    def fill(text):
        return _module_fill(text, self.width)

def shorten(text, width=70, placeholder=" [...]"):
    # Collapse all whitespace runs first (matching Python's own
    # textwrap.shorten), then greedily keep whole words that still fit
    # alongside the placeholder - never cutting a word in half.
    w = int(width)
    words = str(text).split()
    if len(words) == 0:
        return ""
    joined = join(" ", words)
    if len(joined) <= w:
        return joined
    result = words[0]
    i = 1
    truncated = false
    while i < len(words):
        candidate = result + " " + words[i]
        if len(candidate) + len(placeholder) <= w:
            result = candidate
            i = i + 1
        else:
            truncated = true
            break
    if not truncated and len(result) + len(placeholder) <= w:
        return result
    if len(result) + len(placeholder) > w:
        result = result[0:max(0, w - len(placeholder))]
    return result + placeholder

def indent(text, prefix="  ", predicate=null):
    # Matches real Python's textwrap.indent(): splits with line endings
    # kept (via split("\n") + re-appending "\n" to all but the final
    # piece) so a trailing newline round-trips, and the default
    # predicate skips lines that are only whitespace.
    pieces = str(text).split("\n")
    result = []
    i = 0
    n = len(pieces)
    while i < n:
        line = pieces[i]
        if i < n - 1:
            line = line + "\n"
        if line != "":
            if predicate == null:
                should_prefix = strip(line) != ""
            else:
                should_prefix = predicate(line)
            if should_prefix:
                result = append(result, prefix + line)
            else:
                result = append(result, line)
        else:
            result = append(result, line)
        i = i + 1
    return join("", result)

def dedent(text):
    # split("\n") (not splitlines()) keeps a trailing empty entry for a
    # trailing newline, so rejoining with "\n" below reproduces the
    # original line count/trailing newline exactly - splitlines()
    # discards that information, silently stripping a trailing "\n"
    # real Python's dedent() always preserves.
    lines = str(text).split("\n")
    min_indent = null
    i = 0
    while i < len(lines):
        s = lines[i]
        if strip(s) != "":
            spaces = 0
            j = 0
            while j < len(s) and s[j] == " ":
                spaces = spaces + 1
                j = j + 1
            if min_indent == null or spaces < min_indent:
                min_indent = spaces
        i = i + 1
    if min_indent == null or min_indent == 0:
        return text
    result = []
    i = 0
    while i < len(lines):
        s = lines[i]
        if len(s) >= min_indent:
            result = append(result, s[min_indent:])
        else:
            result = append(result, s)
        i = i + 1
    return join("\n", result)
