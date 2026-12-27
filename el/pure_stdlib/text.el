# Pure EL subset of text utilities (Phase 2)


def lower(s):
    out = ''
    i = 0
    while i < len(s):
        c = s[i:i+1]
        # ASCII A-Z to a-z mapping
        if c == 'A':
            c = 'a'
        elif c == 'B':
            c = 'b'
        elif c == 'C':
            c = 'c'
        elif c == 'D':
            c = 'd'
        elif c == 'E':
            c = 'e'
        elif c == 'F':
            c = 'f'
        elif c == 'G':
            c = 'g'
        elif c == 'H':
            c = 'h'
        elif c == 'I':
            c = 'i'
        elif c == 'J':
            c = 'j'
        elif c == 'K':
            c = 'k'
        elif c == 'L':
            c = 'l'
        elif c == 'M':
            c = 'm'
        elif c == 'N':
            c = 'n'
        elif c == 'O':
            c = 'o'
        elif c == 'P':
            c = 'p'
        elif c == 'Q':
            c = 'q'
        elif c == 'R':
            c = 'r'
        elif c == 'S':
            c = 's'
        elif c == 'T':
            c = 't'
        elif c == 'U':
            c = 'u'
        elif c == 'V':
            c = 'v'
        elif c == 'W':
            c = 'w'
        elif c == 'X':
            c = 'x'
        elif c == 'Y':
            c = 'y'
        elif c == 'Z':
            c = 'z'
        out = out + c
        i = i + 1
    return out


def upper(s):
    out = ''
    i = 0
    while i < len(s):
        c = s[i:i+1]
        # ASCII a-z to A-Z mapping
        if c == 'a':
            c = 'A'
        elif c == 'b':
            c = 'B'
        elif c == 'c':
            c = 'C'
        elif c == 'd':
            c = 'D'
        elif c == 'e':
            c = 'E'
        elif c == 'f':
            c = 'F'
        elif c == 'g':
            c = 'G'
        elif c == 'h':
            c = 'H'
        elif c == 'i':
            c = 'I'
        elif c == 'j':
            c = 'J'
        elif c == 'k':
            c = 'K'
        elif c == 'l':
            c = 'L'
        elif c == 'm':
            c = 'M'
        elif c == 'n':
            c = 'N'
        elif c == 'o':
            c = 'O'
        elif c == 'p':
            c = 'P'
        elif c == 'q':
            c = 'Q'
        elif c == 'r':
            c = 'R'
        elif c == 's':
            c = 'S'
        elif c == 't':
            c = 'T'
        elif c == 'u':
            c = 'U'
        elif c == 'v':
            c = 'V'
        elif c == 'w':
            c = 'W'
        elif c == 'x':
            c = 'X'
        elif c == 'y':
            c = 'Y'
        elif c == 'z':
            c = 'Z'
        out = out + c
        i = i + 1
    return out


def _is_space(c):
    return c == ' ' or c == '\t' or c == '\n' or c == '\r'


def lstrip(s, chars=null):
    i = 0
    if chars == null:
        while i < len(s) and _is_space(s[i]):
            i = i + 1
    else:
        while i < len(s) and (s[i] in chars):
            i = i + 1
    return s[i:]


def rstrip(s, chars=null):
    j = len(s) - 1
    if chars == null:
        while j >= 0 and _is_space(s[j]):
            j = j - 1
    else:
        while j >= 0 and (s[j] in chars):
            j = j - 1
    return s[:j+1]


def strip(s, chars=null):
    return lstrip(rstrip(s, chars), chars)


def split(s, sep=null):
    out = []  # If sep None, split on spaces (runs collapsed). If sep provided, split on exact substring.
    if sep == null:
        i = 0  # collapse spaces
        while i < len(s):
            while i < len(s) and _is_space(s[i]):  # skip spaces
                i = i + 1
            if i >= len(s):
                break
            start = i
            while i < len(s) and not _is_space(s[i]):
                i = i + 1
            out.append(s[start:i])
        return out
    # sep provided
    if sep == '':
        i = 0  # split every char
        while i < len(s):
            out.append(s[i:i+1])
            i = i + 1
        return out
    i = 0
    n = len(sep)
    start = 0
    while i <= len(s) - n:
        if s[i:i+n] == sep:
            out.append(s[start:i])
            i = i + n
            start = i
        else:
            i = i + 1
    out.append(s[start:])
    return out


def join(items, sep):
    out = ''
    i = 0
    while i < len(items):
        if i > 0:
            out = out + sep
        out = out + str(items[i])
        i = i + 1
    return out


def replace(s, old, new):
    if old == '':
        out = new  # Insert new between every char and at ends
        i = 0
        while i < len(s):
            out = out + s[i:i+1] + new
            i = i + 1
        return out
    out = ''
    i = 0
    n = len(old)
    while i <= len(s) - n:
        if s[i:i+n] == old:
            out = out + new
            i = i + n
        else:
            out = out + s[i:i+1]
            i = i + 1
    out = out + s[i:]
    return out


def title(s):
    out = ''  # Simple ASCII title-case by word boundaries using space-like chars
    in_word = false
    i = 0
    while i < len(s):
        c = s[i:i+1]
        if _is_space(c):
            out = out + c
            in_word = false
        else:
            if not in_word:  # First char of word - convert to uppercase
                out = out + upper(c)
                in_word = true
            else:  # Rest of word - convert to lowercase
                out = out + lower(c)
        i = i + 1
    return out


def startswith(s, prefix):
    p = str(prefix)
    n = len(p)
    if n > len(s):
        return false
    return s[0:n] == p


def endswith(s, suffix):
    p = str(suffix)
    n = len(p)
    if n > len(s):
        return false
    return s[len(s)-n:] == p


def find(s, sub, start=0):  # return lowest index of sub in s at or after start, -1 if not found
    if start < 0:
        start = 0
    needle = str(sub)
    n = len(needle)
    if n == 0:
        return start if start <= len(s) else len(s)
    i = start
    while i <= len(s) - n:
        if s[i:i+n] == needle:
            return i
        i = i + 1
    return -1


def rfind(s, sub, start=0):  # return highest index of sub in s at or after start, -1 if not found
    if start < 0:
        start = 0
    needle = str(sub)
    n = len(needle)
    if n == 0:
        return len(s)
    i = len(s) - n
    while i >= start:
        if s[i:i+n] == needle:
            return i
        i = i - 1
    return -1


def count(s, sub):  # non-overlapping occurrences of sub in s
    if sub == '':
        return len(s) + 1
    n = 0
    i = 0
    m = len(sub)
    while i <= len(s) - m:
        if s[i:i+m] == sub:
            n = n + 1
            i = i + m
        else:
            i = i + 1
    return n


def _repeat(ch, n):
    out = ''
    i = 0
    while i < n:
        out = out + ch
        i = i + 1
    return out


def ljust(s, width, fillchar=' '):  # Left-justify s to at least width using fillchar
    w = int(width)
    if w <= len(s):
        return s
    fc = str(fillchar)
    if fc == '':
        fc = ' '
    return s + _repeat(fc[0:1], w - len(s))


def rjust(s, width, fillchar=' '):  # Right-justify s to at least width using fillchar
    w = int(width)
    if w <= len(s):
        return s
    fc = str(fillchar)
    if fc == '':
        fc = ' '
    return _repeat(fc[0:1], w - len(s)) + s


def center(s, width, fillchar=' '):  # Center s to at least width using fillchar, matching Python's str.center bias
    w = int(width)
    if w <= len(s):
        return s
    fc = str(fillchar)
    if fc == '':
        fc = ' '
    total = w - len(s)
    left = total // 2
    if total % 2 == 1 and w % 2 == 1:  # CPython gives the extra pad char to the left when both margin and width are odd
        left = left + 1
    right = total - left
    return _repeat(fc[0:1], left) + s + _repeat(fc[0:1], right)


def partition(s, sep):  # Returns (head, sep, tail); if sep not found, (s, '', '')
    if sep == '':
        return ('', '', s)  # Follow Python: if sep is empty, split at start
    idx = find(s, sep, 0)
    if idx == -1:
        return (s, '', '')
    return (s[:idx], sep, s[idx+len(sep):])


def rpartition(s, sep):  # Returns (head, sep, tail); if sep not found, ('', '', s)
    if sep == '':
        return ('', '', s)
    idx = rfind(s, sep, 0)
    if idx == -1:
        return ('', '', s)
    return (s[:idx], sep, s[idx+len(sep):])


__all__ = ['lower', 'upper', 'lstrip', 'rstrip', 'strip', 'split', 'join', 'replace', 'title', 'startswith', 'endswith', 'find', 'rfind', 'count', 'partition', 'rpartition', 'ljust', 'rjust', 'center']
