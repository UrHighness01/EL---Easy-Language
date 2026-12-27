# Pure EL Byte Size Formatting

def _build_mult():
    m = {"B": 1, "KB": 1000, "MB": 1000000}
    m["GB"] = 1000000000
    m["KIB"] = 1024
    m["MIB"] = 1048576
    m["GIB"] = 1073741824
    return m

_MULT = _build_mult()

def format(bytes, decimal=false):
    b = int(bytes)
    if decimal:
        units = ["KB", "MB", "GB"]
        divisor = 1000.0
    else:
        units = ["KiB", "MiB", "GiB"]
        divisor = 1024.0
    if b < int(divisor):
        return str(b) + " B"
    val = float(b)
    i = 0
    while i < len(units):
        val = val / divisor
        if val < divisor or i == len(units) - 1:
            s = str(round(val * 10) / 10)
            if "." in s:
                dot = find(s, ".")
                if len(s) > dot + 2:
                    s = s[0:dot + 2]
            return s + " " + units[i]
        i = i + 1
    return str(int(val)) + " " + units[len(units) - 1]

def parse(size_str):
    s = str(size_str)
    parts = split(s, " ")
    if len(parts) != 2:
        return 0
    val = float(parts[0])
    unit = upper(parts[1])
    if unit in _MULT:
        return int(val * _MULT[unit])
    return int(val)
