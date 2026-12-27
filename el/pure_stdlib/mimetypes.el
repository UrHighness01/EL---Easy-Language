# Pure EL mimetypes - a simplified stand-in for Python's mimetypes
# module. Covers the common, well-known extensions via a static table
# rather than consulting the host OS's mime.types files (what real
# Python's init()/read_mime_types() do), which has no EL-native
# equivalent.

types_map = {
    ".txt": "text/plain", ".html": "text/html", ".htm": "text/html",
    ".css": "text/css", ".csv": "text/csv", ".xml": "text/xml",
    ".js": "text/javascript", ".mjs": "text/javascript",
    ".json": "application/json", ".pdf": "application/pdf",
    ".zip": "application/zip", ".gz": "application/gzip",
    ".tar": "application/x-tar", ".doc": "application/msword",
    ".bin": "application/octet-stream", ".sh": "application/x-sh",
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
    ".gif": "image/gif", ".svg": "image/svg+xml", ".ico": "image/vnd.microsoft.icon",
    ".bmp": "image/bmp", ".webp": "image/webp", ".tiff": "image/tiff",
    ".mp3": "audio/mpeg", ".wav": "audio/x-wav", ".oga": "audio/ogg",
    ".mp4": "video/mp4", ".mpeg": "video/mpeg", ".webm": "video/webm",
    ".avi": "video/x-msvideo", ".py": "text/x-python",
    ".c": "text/x-csrc", ".h": "text/x-chdr",
}

common_types = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".mid": "audio/midi",
    ".midi": "audio/midi", ".pct": "image/pict", ".pic": "image/pict",
    ".pict": "image/pict", ".rtx": "text/richtext", ".xul": "text/xul",
}

encodings_map = {
    ".gz": "gzip", ".Z": "compress", ".bz2": "bzip2", ".xz": "xz", ".br": "br",
}

suffix_map = {
    ".tgz": ".tar.gz", ".taz": ".tar.gz", ".svgz": ".svg.gz", ".tz": ".tar.gz",
}

inited = true

def _splitext(url):
    i = len(url) - 1
    while i >= 0:
        c = url[i]
        if c == ".":
            return (url[0:i], url[i:])
        if c == "/" or c == "\\":
            break
        i = i - 1
    return (url, "")

def guess_type(url, strict=true):
    # Real Python resolves suffix_map first (looping, since a resolved
    # suffix can itself land on another suffix_map entry) and only then
    # resolves encodings_map once on what's left. Doing encodings_map
    # first - as this used to - misses the suffix_map rewrite entirely
    # for compound suffixes like .tgz/.svgz/.taz/.tz, so they fell
    # through to the wrong types_map entry (e.g. "application/gzip"
    # instead of "application/x-tar") and lost their encoding.
    url = str(url)
    base, ext = _splitext(url)
    while ext in suffix_map:
        base, ext = _splitext(base + suffix_map[ext])

    if ext in encodings_map:
        encoding = encodings_map[ext]
        base, ext = _splitext(base)
    else:
        encoding = null

    if ext in types_map:
        return (types_map[ext], encoding)
    if not strict and ext in common_types:
        return (common_types[ext], encoding)
    return (null, encoding)

def guess_all_extensions(type, strict=true):
    result = []
    table = types_map
    for ext in table:
        if table[ext] == type:
            result.append(ext)
    if not strict:
        for ext in common_types:
            if common_types[ext] == type and ext not in result:
                result.append(ext)
    return result

def guess_extension(type, strict=true):
    all_exts = guess_all_extensions(type, strict)
    if len(all_exts) == 0:
        return null
    # Returns the first match in types_map's own declared order (e.g.
    # ".html" before ".htm") rather than alphabetically sorting, which
    # would otherwise pick the "wrong" (though still valid) extension
    # for some types compared to real Python's own preference.
    return all_exts[0]

def add_type(type, ext, strict=true):
    if strict:
        types_map[ext] = type
    else:
        common_types[ext] = type

__all__ = ['types_map', 'common_types', 'encodings_map', 'suffix_map', 'inited',
           'guess_type', 'guess_all_extensions', 'guess_extension', 'add_type']
