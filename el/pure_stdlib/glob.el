# Pure EL glob - drop-in-style replacement for Python's glob module.
# Built on the same builtins (list_dir, is_dir, os_sep) and fnmatch
# approach pathlib.el's own Path.glob()/rglob() already use, but
# supporting full pathname patterns (wildcards in any path segment,
# not just the last one) and "**" recursive segments, matching real
# Python's glob.glob().

_builtin_list_dir = list_dir
_builtin_is_dir = is_dir
_builtin_os_sep = os_sep
_builtin_file_exists = file_exists

def _fnmatch(name, pattern):
    f = py_import("fnmatch")
    return f.fnmatch(name, pattern)

def _has_magic(segment):
    for ch in segment:
        if ch == "*" or ch == "?" or ch == "[":
            return true
    return false

def _listdir_safe(dirpath):
    try:
        return _builtin_list_dir(dirpath if dirpath != "" else ".")
    except (FileNotFoundError, NotADirectoryError, PermissionError):
        return []

def _join(base, name):
    if base == "":
        return name
    sep = _builtin_os_sep()
    if base[-1] == sep:
        return base + name
    return base + sep + name

def _double_star_entries(base, rest):
    # "**" matches zero or more directories - visits `base` and every
    # directory beneath it exactly once (a plain worklist/stack, not
    # recursion-within-the-entries-loop, specifically to avoid a
    # directory being yielded both as a loop entry and again from its
    # own recursive call). For each directory visited, `rest` is tried
    # directly against its contents via _iglob (which, when rest is
    # empty, just matches the directory itself); plain files are
    # yielded directly here since they're never visited via the stack.
    stack = [base]
    i = 0
    while i < len(stack):
        d = stack[i]
        i = i + 1
        for sub in _iglob(d, rest, true):
            yield sub
        for entry in _listdir_safe(d):
            if entry[0] == ".":
                continue
            full = _join(d, entry)
            if _builtin_is_dir(full):
                stack.append(full)
            elif len(rest) == 0:
                yield full

def _iglob(base, segments, recursive):
    if len(segments) == 0:
        yield base
        return

    seg = segments[0]
    rest = segments[1:]

    if seg == "**" and recursive:
        # "**" matches the current directory plus every directory
        # beneath it, recursively, with `rest` tried against each one -
        # when `rest` is empty that just matches the directory (and its
        # files) itself, real Python's own "**"-as-final-segment
        # semantics.
        for sub in _double_star_entries(base, rest):
            yield sub
        return

    if not _has_magic(seg):
        full = _join(base, seg) if seg != "" else base
        if len(rest) == 0:
            if _builtin_file_exists(full):
                yield full
        else:
            if _builtin_is_dir(full):
                for sub in _iglob(full, rest, recursive):
                    yield sub
        return

    for entry in _listdir_safe(base):
        if entry[0] == "." and (len(seg) == 0 or seg[0] != "."):
            continue
        if _fnmatch(entry, seg):
            full = _join(base, entry)
            if len(rest) == 0:
                yield full
            elif _builtin_is_dir(full):
                for sub in _iglob(full, rest, recursive):
                    yield sub

def _split_pattern(pattern):
    sep = _builtin_os_sep()
    base = ""
    rest = pattern
    if len(pattern) > 0 and pattern[0] == sep:
        base = sep
        rest = pattern[1:]
    segments = []
    current = ""
    for ch in rest:
        if ch == sep:
            segments.append(current)
            current = ""
        else:
            current = current + ch
    segments.append(current)
    return base, [s for s in segments if s != ""]

def glob(pattern, recursive=false):
    base, segments = _split_pattern(pattern)
    return list(_iglob(base, segments, recursive))

def iglob(pattern, recursive=false):
    base, segments = _split_pattern(pattern)
    return _iglob(base, segments, recursive)

def escape(pathname):
    # Bracket-escape every glob-magic character so the string is
    # matched literally, matching real Python's glob.escape(). Only
    # "*", "?" and "[" are magic - "]" on its own has no special
    # meaning to fnmatch outside of a "[...]" set, so real Python
    # leaves it untouched; escaping it here would needlessly turn it
    # into a one-character "[...]" set.
    result = ""
    for ch in pathname:
        if ch == "*" or ch == "?" or ch == "[":
            result = result + "[" + ch + "]"
        else:
            result = result + ch
    return result

__all__ = ['glob', 'iglob', 'escape']
