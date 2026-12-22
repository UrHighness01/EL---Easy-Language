# Pure EL shlex module — shell-like string splitting/quoting, no Python FFI
#
# Mirrors the behavior of Python's shlex.split/quote/join in posix mode
# (the only mode el/stdlib/shlex.py's callers actually use).

_SAFE_SYMBOLS = "@%+=:,./-_"

def _is_safe_char(ch):
    if isalpha(ch) or isdigit(ch):
        return true
    return ch in _SAFE_SYMBOLS

def _is_whitespace(ch):
    return ch == " " or ch == "\t" or ch == "\n" or ch == "\r"

def split(s, comments=false, posix=true):
    text = str(s)
    n = len(text)
    tokens = []
    cur = ""
    have_token = false
    i = 0
    while i < n:
        ch = text[i]
        if comments and ch == "#":
            if have_token:
                tokens = append(tokens, cur)
                cur = ""
                have_token = false
            i = n
        elif _is_whitespace(ch):
            if have_token:
                tokens = append(tokens, cur)
                cur = ""
                have_token = false
            i = i + 1
        elif ch == "'":
            have_token = true
            i = i + 1
            j = i
            closed = false
            while j < n:
                if text[j] == "'":
                    closed = true
                    break
                j = j + 1
            if not closed:
                raise "ValueError: No closing quotation"
            cur = cur + text[i:j]
            i = j + 1
        elif ch == "\"":
            have_token = true
            i = i + 1
            closed = false
            while i < n:
                c2 = text[i]
                if c2 == "\"":
                    closed = true
                    i = i + 1
                    break
                elif c2 == "\\" and i + 1 < n and (text[i + 1] == "\\" or text[i + 1] == "\""):
                    cur = cur + text[i + 1]
                    i = i + 2
                else:
                    cur = cur + c2
                    i = i + 1
            if not closed:
                raise "ValueError: No closing quotation"
        elif ch == "\\":
            have_token = true
            if i + 1 >= n:
                raise "ValueError: No escaped character"
            cur = cur + text[i + 1]
            i = i + 2
        else:
            have_token = true
            cur = cur + ch
            i = i + 1
    if have_token:
        tokens = append(tokens, cur)
    return tokens

def quote(s):
    text = str(s)
    if text == "":
        return "''"
    i = 0
    all_safe = true
    while i < len(text):
        if not _is_safe_char(text[i]):
            all_safe = false
            break
        i = i + 1
    if all_safe:
        return text
    escaped = replace(text, "'", "'\"'\"'")
    return "'" + escaped + "'"

def join(tokens):
    result = ""
    i = 0
    while i < len(tokens):
        if i > 0:
            result = result + " "
        result = result + quote(tokens[i])
        i = i + 1
    return result
