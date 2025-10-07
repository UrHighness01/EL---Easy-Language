# Pure EL subset of fs module (Phase 2)
# High-level helpers layered on top of minimal assumptions:
# - We assume low-level builtins for basic file operations exist in the runtime.
#   For now, this pure subset focuses on path manipulation and composable helpers
#   that don't require direct OS syscalls.

# Path helpers

def join(a, b=None, c=None, d=None):
    parts = []
    parts.append(str(a))
    if b is not None: parts.append(str(b))
    if c is not None: parts.append(str(c))
    if d is not None: parts.append(str(d))
    # Join using OS separator available from runtime (fallback '/')
    sep = get_os_sep()
    # Clean duplicate separators
    out = ''
    i = 0
    while i < len(parts):
        p = parts[i]
        if i == 0:
            out = p.rstrip(sep)
        else:
            out = out.rstrip(sep) + sep + p.lstrip(sep)
        i = i + 1
    if out == '':
        return '.'
    return out


def basename(path):
    sep = get_os_sep()
    # Remove trailing separators
    p = path
    while len(p) > 1 and p.endswith(sep):
        p = p[:-1]
    # Find last sep
    idx = -1
    i = 0
    while i < len(p):
        if p[i] == sep:
            idx = i
        i = i + 1
    if idx == -1:
        return p
    return p[idx+1:]


def dirname(path):
    sep = get_os_sep()
    # Remove trailing separators
    p = path
    while len(p) > 1 and p.endswith(sep):
        p = p[:-1]
    # Find last sep
    idx = -1
    i = 0
    while i < len(p):
        if p[i] == sep:
            idx = i
        i = i + 1
    if idx == -1:
        return '.'
    if idx == 0:
        return sep
    return p[:idx]


def ext(path):
    # Return final suffix including the dot, if any
    base = basename(path)
    dot = -1
    i = 0
    while i < len(base):
        if base[i] == '.':
            dot = i
        i = i + 1
    if dot <= 0:
        return ''
    return base[dot:]


# In-place read_lines/write_lines helpers can be added when low-level file IO
# builtins are exposed for EL-only implementations.

__all__ = [
    'join', 'basename', 'dirname', 'ext'
]
