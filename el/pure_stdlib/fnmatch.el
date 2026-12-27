# Pure EL fnmatch - drop-in replacement for Python's fnmatch module.
# Unix shell-style wildcard matching (*, ?, [seq], [!seq]).

import re

def translate(pat):
    # Mirrors real Python's fnmatch.translate(): converts a shell
    # wildcard pattern into an equivalent regex pattern string.
    i = 0
    n = len(pat)
    res = ""
    while i < n:
        c = pat[i]
        i = i + 1
        if c == "*":
            res = res + ".*"
        elif c == "?":
            res = res + "."
        elif c == "[":
            j = i
            if j < n and pat[j] == "!":
                j = j + 1
            if j < n and pat[j] == "]":
                j = j + 1
            while j < n and pat[j] != "]":
                j = j + 1
            if j >= n:
                res = res + "\\["
            else:
                stuff = pat[i:j]
                if "-" not in stuff:
                    stuff = stuff.replace("\\", "\\\\")
                else:
                    chunks = []
                    k = i + 1 if pat[i] == "!" else i
                    while true:
                        k = stuff.find("-", k + 1)
                        if k < 0 or k >= len(stuff) - 1:
                            break
                        k = k + 1
                    stuff = stuff.replace("\\", "\\\\")
                i = j + 1
                if stuff == "" or stuff == "!":
                    stuff = "\\-"
                elif stuff[0] == "!":
                    stuff = "^" + stuff[1:]
                elif stuff[0] == "^" or stuff[0] == "[":
                    stuff = "\\" + stuff
                res = res + "[" + stuff + "]"
        else:
            res = res + re.escape(c)
    return "(?s:" + res + ")\\Z"

def fnmatchcase(name, pat):
    regex = re.compile(translate(pat))
    return regex.match(str(name)) is not null

def fnmatch(name, pat):
    # On case-sensitive filesystems (the only kind this module models -
    # there's no EL equivalent of os.path.normcase's platform-specific
    # case folding), fnmatch() and fnmatchcase() behave identically.
    return fnmatchcase(name, pat)

def filter(names, pat):
    regex = re.compile(translate(pat))
    result = []
    for name in names:
        if regex.match(str(name)) is not null:
            result = append(result, name)
    return result

__all__ = ['fnmatch', 'fnmatchcase', 'filter', 'translate']
