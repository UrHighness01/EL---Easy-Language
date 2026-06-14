# Pure EL Tar Module — tar archive utilities

def _format_octal(n, digits):
    num = int(n)
    result = ""
    while num > 0:
        result = chr(48 + (num % 8)) + result
        num = num // 8
    while len(result) < digits:
        result = "0" + result
    return result

def _make_header(name, size, type_flag="0"):
    h = ""
    h = h + name
    while len(h) < 100:
        h = h + chr(0)
    h = h + _format_octal(size, 12)
    h = h + chr(0)
    while len(h) < 512:
        h = h + chr(0)
    return h

def create_member(name, content):
    data = str(content)
    header = _make_header(name, len(data))
    padded = header + data
    while len(padded) % 512 != 0:
        padded = padded + chr(0)
    return padded
