# Pure EL Tar Module — POSIX ustar archive creation, no Python FFI
#
# Produces archives that conform to the POSIX ustar header layout (same
# format python's tarfile module reads), including a correct checksum,
# mode/uid/gid/mtime fields, and the "ustar" magic — not just a
# tar-shaped block of padding.

def _format_octal(n, digits):
    num = int(n)
    result = ""
    while num > 0:
        result = chr(48 + (num % 8)) + result
        num = num // 8
    while len(result) < digits:
        result = "0" + result
    return result

def _oct_field(n, width):
    # width bytes total: (width - 1) octal digits + a trailing NUL
    return _format_octal(n, width - 1) + chr(0)

def _pad_field(s, width):
    out = s
    while len(out) < width:
        out = out + chr(0)
    return out

def _checksum(header):
    # Sum of all 512 bytes with the 8 checksum bytes treated as spaces.
    total = 0
    i = 0
    while i < len(header):
        if i >= 148 and i < 156:
            total = total + 32
        else:
            total = total + ord(header[i])
        i = i + 1
    return total

def _make_header(name, size, mode=420, uid=0, gid=0, mtime=0, type_flag="0"):
    h = _pad_field(name, 100)
    h = h + _oct_field(mode, 8)
    h = h + _oct_field(uid, 8)
    h = h + _oct_field(gid, 8)
    h = h + _oct_field(size, 12)
    h = h + _oct_field(mtime, 12)
    h = h + "        "          # checksum placeholder (8 spaces), filled in below
    h = h + type_flag
    h = h + _pad_field("", 100)  # linkname
    h = h + _pad_field("ustar", 6)
    h = h + "00"                 # ustar version
    h = h + _pad_field("", 32)   # uname
    h = h + _pad_field("", 32)   # gname
    h = h + _oct_field(0, 8)     # devmajor
    h = h + _oct_field(0, 8)     # devminor
    h = h + _pad_field("", 155)  # prefix
    while len(h) < 512:
        h = h + chr(0)

    chksum = _checksum(h)
    chk_str = _format_octal(chksum, 6) + chr(0) + " "
    h = h[0:148] + chk_str + h[156:512]
    return h

def create_member(name, content):
    data = str(content)
    header = _make_header(name, len(data))
    padded = header + data
    while len(padded) % 512 != 0:
        padded = padded + chr(0)
    return padded

def create_archive(members):
    # members: list of [name, content] pairs
    result = ""
    i = 0
    while i < len(members):
        result = result + create_member(members[i][0], members[i][1])
        i = i + 1
    # Two 512-byte zero blocks mark the end of the archive (POSIX requirement)
    end_block = ""
    j = 0
    while j < 1024:
        end_block = end_block + chr(0)
        j = j + 1
    return result + end_block
