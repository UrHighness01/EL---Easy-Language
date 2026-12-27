# Pure EL MIME Module - MIME type constants
    
def _build_types():
    t = {}
    t["html"] = "text/html"
    t["htm"] = "text/html"
    t["css"] = "text/css"
    t["js"] = "application/javascript"
    t["json"] = "application/json"
    t["xml"] = "application/xml"
    t["txt"] = "text/plain"
    t["md"] = "text/markdown"
    t["csv"] = "text/csv"
    t["png"] = "image/png"
    t["jpg"] = "image/jpeg"
    t["jpeg"] = "image/jpeg"
    t["gif"] = "image/gif"
    t["svg"] = "image/svg+xml"
    t["ico"] = "image/x-icon"
    t["webp"] = "image/webp"
    t["mp3"] = "audio/mpeg"
    t["wav"] = "audio/wav"
    t["ogg"] = "audio/ogg"
    t["mp4"] = "video/mp4"
    t["webm"] = "video/webm"
    t["pdf"] = "application/pdf"
    t["zip"] = "application/zip"
    t["gz"] = "application/gzip"
    t["tar"] = "application/x-tar"
    return t

_MIME = _build_types()

def guess_type(filename, default="application/octet-stream"):
    dot = -1
    i = 0
    while i < len(filename):
        if filename[i] == ".":
            dot = i
        i = i + 1
    if dot >= 0:
        ext = filename[dot + 1:].lower()
        if ext in _MIME:
            return _MIME[ext]
    return default

def guess_extension(mime_type, default=".bin"):
    for ext in _MIME:
        if _MIME[ext] == mime_type:
            return "." + ext
    return default

def types():
    result = {}
    for k in _MIME:
        result[k] = _MIME[k]
    return result

def is_text(mime_type):
    if "text/" in mime_type:
        return true
    if "json" in mime_type or "javascript" in mime_type or "xml" in mime_type:
        return true
    return false

def is_image(mime_type):
    return "image/" in mime_type

def is_audio(mime_type):
    return "audio/" in mime_type

def is_video(mime_type):
    return "video/" in mime_type
