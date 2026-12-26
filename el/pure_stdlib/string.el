# Pure EL string - drop-in replacement for Python's string module.
# Common string constants and helpers.

ascii_lowercase = "abcdefghijklmnopqrstuvwxyz"
ascii_uppercase = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ascii_letters = ascii_lowercase + ascii_uppercase
digits = "0123456789"
hexdigits = "0123456789abcdefABCDEF"
octdigits = "01234567"
whitespace = " \t\n\r\x0b\x0c"
punctuation = "!" + chr(34) + "#$%&" + chr(39) + "()*+,-./:;<=>?@[\\]^_`{|}~"
printable = digits + ascii_letters + punctuation + whitespace

def capwords(s, sep=null):
    if sep is null:
        words = s.split()
        joiner = " "
    else:
        words = s.split(sep)
        joiner = sep
    capped = [w[0:1].upper() + w[1:].lower() for w in words]
    return joiner.join(capped)

def _is_ident_char(c, first):
    if c == "_" or c.isalpha():
        return true
    if not first and c.isdigit():
        return true
    return false

class Template:
    def __init__(template):
        self.template = template

    def _scan():
        # Yields (kind, text) pairs: kind is "literal", "ident", or "braced".
        parts = []
        buf = []
        s = self.template
        i = 0
        n = len(s)
        while i < n:
            c = s[i]
            if c == "$" and i + 1 < n:
                nxt = s[i + 1]
                if nxt == "$":
                    buf.append("$")
                    i += 2
                    continue
                if nxt == "{":
                    if buf:
                        parts.append(("literal", "".join(buf)))
                        buf = []
                    end = s.find("}", i + 2)
                    if end == -1:
                        raise ValueError("Invalid placeholder in string: unterminated ${")
                    parts.append(("ident", s[i + 2:end]))
                    i = end + 1
                    continue
                if _is_ident_char(nxt, true):
                    if buf:
                        parts.append(("literal", "".join(buf)))
                        buf = []
                    j = i + 1
                    while j < n and _is_ident_char(s[j], false):
                        j += 1
                    parts.append(("ident", s[i + 1:j]))
                    i = j
                    continue
            buf.append(c)
            i += 1
        if buf:
            parts.append(("literal", "".join(buf)))
        return parts

    def substitute(*args, **kwargs):
        mapping = args[0] if args else kwargs
        if args and kwargs:
            for k in kwargs:
                mapping[k] = kwargs[k]
        out = []
        for kind, text in self._scan():
            if kind == "literal":
                out.append(text)
            else:
                if text not in mapping:
                    raise KeyError(text)
                out.append(str(mapping[text]))
        return "".join(out)

    def get_identifiers():
        # Real Python's Template.get_identifiers() is 3.11+, but this
        # is pure EL logic with no version dependency at all, so it's
        # unconditionally available here regardless of the host Python.
        # Returns each identifier once, in first-appearance order.
        seen = []
        for kind, text in self._scan():
            if kind != "literal" and text not in seen:
                seen.append(text)
        return seen

    def is_valid():
        try:
            self._scan()
            return true
        except ValueError:
            return false

    def safe_substitute(*args, **kwargs):
        mapping = args[0] if args else kwargs
        if args and kwargs:
            for k in kwargs:
                mapping[k] = kwargs[k]
        out = []
        for kind, text in self._scan():
            if kind == "literal":
                out.append(text)
            elif text in mapping:
                out.append(str(mapping[text]))
            else:
                out.append("$" + text)
        return "".join(out)

__all__ = ['ascii_letters', 'ascii_lowercase', 'ascii_uppercase', 'digits', 'hexdigits', 'octdigits', 'punctuation', 'printable', 'whitespace', 'capwords', 'Template']
