# Pure EL subset of fs module (Phase 2)
# High-level helpers layered on top of minimal assumptions:
# - We assume low-level builtins for basic file operations exist in the runtime.
#   For now, this pure subset focuses on path manipulation and composable helpers
#   that don't require direct OS syscalls.

# Path helpers

# Internal: get OS separator - use builtin instead of Python import
def _os_sep():
    return os_sep()

def get_os_sep():
    return _os_sep()

def join(a, b=null, c=null, d=null):
    parts = []
    parts.append(str(a))
    if b != null:
        parts.append(str(b))
    if c != null:
        parts.append(str(c))
    if d != null:
        parts.append(str(d))
    sep = _os_sep()
    # Reset behavior: if a later part is absolute or drive-anchored, drop previous
    out = ''
    base_drive = ''
    i = 0
    while i < len(parts):
        p = parts[i]
        d = _drive(p)
        is_abs = (len(p) > 0 and p[0] == sep) or (d != '' and len(p) > 2 and p[2] == sep)
        if d != '' or is_abs:  # reset to this part (drop previous path)
            base_drive = d
            out = p
        else:
            if out == '':
                out = p
            else:
                out = out.rstrip(sep) + sep + p.lstrip(sep)
        i = i + 1
    if out == '':
        return '.'
    return out


def basename(path):
    # Matches Python's os.path.basename: found by splitting at the LAST
    # separator without first stripping trailing separators. A path
    # ending in a separator (e.g. "foo/bar/") therefore has an EMPTY
    # basename, since everything after the final separator is ''.
    # Previously this stripped trailing separators first, so
    # basename("foo/bar/") wrongly returned "bar" (real Python: '').
    sep = _os_sep()
    p = path
    idx = -1
    i = 0
    while i < len(p):
        if p[i] == sep:
            idx = i
        i = i + 1
    return p[idx+1:]


def dirname(path):
    # Matches Python's os.path.dirname for the head portion: split at the
    # LAST separator (without pre-stripping trailing separators), then
    # strip trailing separators from the head UNLESS the head consists
    # entirely of separators (e.g. dirname("/") == "/"). A path with no
    # separator keeps EL's own convention of returning '.' (current dir)
    # rather than Python's ''.
    # Previously this stripped trailing separators from the whole path
    # BEFORE searching for the last separator, so dirname("foo/bar/")
    # wrongly returned "foo" (real Python: "foo/bar").
    sep = _os_sep()
    p = path
    idx = -1
    i = 0
    while i < len(p):
        if p[i] == sep:
            idx = i
        i = i + 1
    if idx == -1:
        return '.'
    head = p[:idx+1]
    all_sep = true
    j = 0
    while j < len(head):
        if head[j] != sep:
            all_sep = false
            break
        j = j + 1
    if not all_sep:
        head = head.rstrip(sep)
    if head == '':
        return sep
    return head


def ext(path):      # Return final suffix including the dot, if any
    base = basename(path)
    dot = -1
    i = 0
    while i < len(base):
        if base[i] == '.':
            dot = i
        i = i + 1
    if dot <= 0:
        return ''
    # Matches Python's os.path.splitext: a run of leading dots before
    # the final dot doesn't count as a real extension marker. Names
    # made up entirely of dots up to that point (e.g. "...", the
    # dotfile "..txt", or "....txt") have NO extension - only when at
    # least one non-dot character appears before the final dot is it
    # actually split into stem+ext. Previously this only rejected a
    # dot at index 0, so e.g. ext("..txt") wrongly returned ".txt"
    # (real Python: '') and ext("...") wrongly returned "." (real
    # Python: '').
    j = 0
    has_name_char = false
    while j < dot:
        if base[j] != '.':
            has_name_char = true
            break
        j = j + 1
    if not has_name_char:
        return ''
    return base[dot:]


def split(path):      # Return (dirname, basename)
    return (dirname(path), basename(path))


def splitext(path):      # Return (root, ext) where ext includes the dot or ''
    b = basename(path)
    d = dirname(path)
    e = ext(path)
    if e == '':
        return (path, '')
    # Remove trailing ext from basename
    root = b[:len(b) - len(e)]
    if d == '.' or d == '':
        return (root, e)
    sep = _os_sep()
    return (d + sep + root, e)


def stem(path):      # Basename without its final extension
    b = basename(path)
    e = ext(path)
    if e == '':
        return b
    return b[:len(b) - len(e)]


def isabs(path):      # Conservative check: absolute if starts with sep or drive letter like 'C:\\'
    sep = _os_sep()
    if len(path) == 0:
        return false
    if path[0] == sep:
        return true
    # Windows drive prefix 'X:' optionally followed by sep
    if len(path) >= 2:
        c = path[0]
        if ((c >= 'A' and c <= 'Z') or (c >= 'a' and c <= 'z')) and path[1] == ':':
            return true
    return false


def normalize(path):      # Normalize path: collapse duplicate separators and resolve '.' and '..' conservatively.
    sep = _os_sep()
    if path == '':
        return '.'
    # Split into segments
    drv = _drive(path)
    path_rest = path
    if drv != '':
        path_rest = path[len(drv):]
    is_abs = false
    if len(path_rest) > 0 and path_rest[0] == sep:
        is_abs = true
    parts = []
    i = 0
    start = 0
    while i < len(path_rest):
        if path_rest[i] == sep:
            if i > start:
                parts.append(path_rest[start:i])
            start = i + 1
        i = i + 1
    if start < len(path_rest):
        parts.append(path_rest[start:])
    # Filter empty and process dot segments
    stack = []
    k = 0
    while k < len(parts):
        seg = parts[k]
        if seg == '' or seg == '.':  # skip
            pass
        elif seg == '..':
            if len(stack) > 0 and stack[len(stack)-1] != '..':
                stack.pop()
            else:
                if not is_abs:
                    stack.append('..')
                # if absolute, ignore extra '..' beyond root
        else:
            stack.append(seg)
        k = k + 1
    # Rebuild
    if is_abs:
        out = sep
    else:
        out = ''
    j = 0
    while j < len(stack):
        if out == '' or out == sep:
            out = out + stack[j]
        else:
            out = out + sep + stack[j]
        j = j + 1
    if out == '':
        return (drv + sep) if is_abs and drv != '' else (sep if is_abs else (drv + '.' if drv != '' else '.'))
    return (drv + out) if drv != '' else out


def _split_segments(path):
    sep = _os_sep()
    parts = []
    i = 0
    start = 0
    while i < len(path):
        if path[i] == sep:
            if i > start:
                parts.append(path[start:i])
            start = i + 1
        i = i + 1
    if start < len(path):
        parts.append(path[start:])
    # remove empty segments
    cleaned = []
    j = 0
    while j < len(parts):
        if parts[j] != '':
            cleaned.append(parts[j])
        j = j + 1
    return cleaned


def _drive(path):      # Return Windows-style drive prefix like 'C:' if present, else ''
    if len(path) >= 2:
        c = path[0]
        if ((c >= 'A' and c <= 'Z') or (c >= 'a' and c <= 'z')) and path[1] == ':':
            return path[0:2]
    return ''


def splitdrive(path):      # Split into (drive, tail). Drive like 'C:' if present, else ''.
    d = _drive(path)
    if d == '':
        return ('', path)
    return (d, path[len(d):])


def with_suffix(path, new_ext):      # Replace final extension with new_ext ('' removes). new_ext may start with '.' or be empty.
    d, b = split(path)
    base = b
    e = ext(base)
    stem_only = base if e == '' else base[:len(base) - len(e)]
    ne = str(new_ext)
    if ne != '' and ne[0] != '.':
        ne = '.' + ne
    new_base = stem_only + ne
    if d == '.' or d == '':
        return new_base
    sep = _os_sep()
    return d + sep + new_base


def with_stem(path, new_stem):      # Replace basename's stem, keep extension unchanged.
    d, b = split(path)
    e = ext(b)
    nb = str(new_stem) + e
    if d == '.' or d == '':
        return nb
    sep = _os_sep()
    return d + sep + nb


def commonprefix(paths):      # Segment-based common prefix; returns string path
    if paths == null:
        return ''
    if len(paths) == 0:
        return ''
    sep = _os_sep()
    p0n = normalize(paths[0])
    segs0 = _split_segments(p0n)
    d0 = _drive(paths[0])
    # compute
    pref = []
    i = 0
    while i < len(segs0):
        pref.append(segs0[i])
        i = i + 1
    idx = 1
    while idx < len(paths):
        pn = normalize(paths[idx])
        segs = _split_segments(pn)
        d = _drive(paths[idx])
        # If both have drives and they differ, no common prefix beyond ''
        if d0 != '' and d != '' and d0 != d:
            pref = []
            break
        # shrink pref to match
        k = 0
        new_pref = []
        while k < len(pref) and k < len(segs) and pref[k] == segs[k]:
            new_pref.append(pref[k])
            k = k + 1
        pref = new_pref
        idx = idx + 1
        if len(pref) == 0:
            break
    # build string
    out = ''
    j = 0
    while j < len(pref):
        if out == '':
            out = pref[j]
        else:
            out = out + sep + pref[j]
        j = j + 1
    return out if out != '' else ''


def commonpath(paths):      # Segment-aware common path with conservative drive handling
    if paths == null or len(paths) == 0:
        return ''
    d0 = _drive(paths[0])
    i = 1
    while i < len(paths):
        di = _drive(paths[i])
        if d0 != '' and di != '' and d0 != di:
            return ''
        # Reject mixing absolute and relative paths
        if isabs(paths[0]) != isabs(paths[i]):
            return ''
        i = i + 1
    return commonprefix(paths)


def relpath(path, start=null):      # Compute relative path from start to path
    sep = _os_sep()
    if start == null:
        start = '.'
    a = normalize(start)
    b = normalize(path)
    # if one is absolute and other not, return b as-is
    if isabs(a) != isabs(b):
        return b
    # if drives differ (both absolute), return b as-is
    da = _drive(start)
    db = _drive(path)
    if da != '' and db != '' and da != db:
        return b
    aseg = _split_segments(a)
    bseg = _split_segments(b)
    # compute common length
    i = 0
    while i < len(aseg) and i < len(bseg) and aseg[i] == bseg[i]:
        i = i + 1
    # up moves
    up = []
    j = i
    while j < len(aseg):
        up.append('..')
        j = j + 1
    # down moves
    down = []
    k = i
    while k < len(bseg):
        down.append(bseg[k])
        k = k + 1
    parts = []
    p = 0
    while p < len(up):
        parts.append(up[p])
        p = p + 1
    q = 0
    while q < len(down):
        parts.append(down[q])
        q = q + 1
    if len(parts) == 0:
        return '.'
    # join
    out = parts[0]
    r = 1
    while r < len(parts):
        out = out + sep + parts[r]
        r = r + 1
    return out


# In-place read_lines/write_lines helpers can be added when low-level file IO
# builtins are exposed for EL-only implementations.

__all__ = ['get_os_sep', 'join', 'basename', 'dirname', 'ext', 'split', 'splitext', 'stem', 'isabs', 'normalize', 'splitdrive', 'with_suffix', 'with_stem', 'commonprefix', 'commonpath', 'relpath']

