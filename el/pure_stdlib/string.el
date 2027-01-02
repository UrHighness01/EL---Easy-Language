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
    delimiter = "$"

    def __init__(template):
        self.template = template

    def _scan():
        # Yields (kind, text) pairs: kind is "literal", "ident", or "braced".
        parts = []
        buf = []
        s = self.template
        d = self.delimiter
        dlen = len(d)
        i = 0
        n = len(s)
        while i < n:
            if s[i:i + dlen] == d:
                rest_start = i + dlen
                if rest_start < n and s[rest_start:rest_start + dlen] == d:
                    buf.append(d)
                    i = rest_start + dlen
                    continue
                if rest_start < n and s[rest_start] == "{":
                    if buf:
                        parts.append(("literal", "".join(buf)))
                        buf = []
                    end = s.find("}", rest_start + 1)
                    if end == -1:
                        raise ValueError("Invalid placeholder in string: unterminated " + d + "{")
                    parts.append(("ident", s[rest_start + 1:end]))
                    i = end + 1
                    continue
                if rest_start < n and _is_ident_char(s[rest_start], true):
                    if buf:
                        parts.append(("literal", "".join(buf)))
                        buf = []
                    j = rest_start + 1
                    while j < n and _is_ident_char(s[j], false):
                        j += 1
                    parts.append(("ident", s[rest_start:j]))
                    i = j
                    continue
                # A delimiter not followed by '$', '{', or an identifier
                # start (including a trailing delimiter at end of string)
                # is invalid - matching real Python's Template, which
                # raises here rather than treating it as literal text.
                raise ValueError("Invalid placeholder in string: line 1, col " + str(i + 1))
            buf.append(s[i])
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

    def _scan_safe():
        # Like _scan(), but never raises: malformed placeholders (an
        # unterminated ${ or a bare delimiter not followed by '$', '{',
        # or an identifier start) are kept as literal text instead,
        # matching real Python's Template.safe_substitute - which is
        # documented to tolerate invalid placeholders/delimiters that
        # would otherwise raise from substitute()/_scan().
        parts = []
        buf = []
        s = self.template
        d = self.delimiter
        dlen = len(d)
        i = 0
        n = len(s)
        while i < n:
            if s[i:i + dlen] == d:
                rest_start = i + dlen
                if rest_start < n and s[rest_start:rest_start + dlen] == d:
                    buf.append(d)
                    i = rest_start + dlen
                    continue
                if rest_start < n and s[rest_start] == "{":
                    end = s.find("}", rest_start + 1)
                    if end == -1:
                        buf.append(s[i:n])
                        i = n
                        continue
                    if buf:
                        parts.append(("literal", "".join(buf)))
                        buf = []
                    parts.append(("ident", s[rest_start + 1:end]))
                    i = end + 1
                    continue
                if rest_start < n and _is_ident_char(s[rest_start], true):
                    if buf:
                        parts.append(("literal", "".join(buf)))
                        buf = []
                    j = rest_start + 1
                    while j < n and _is_ident_char(s[j], false):
                        j += 1
                    parts.append(("ident", s[rest_start:j]))
                    i = j
                    continue
                buf.append(d)
                i = rest_start
                continue
            buf.append(s[i])
            i += 1
        if buf:
            parts.append(("literal", "".join(buf)))
        return parts

    def safe_substitute(*args, **kwargs):
        mapping = args[0] if args else kwargs
        if args and kwargs:
            for k in kwargs:
                mapping[k] = kwargs[k]
        out = []
        for kind, text in self._scan_safe():
            if kind == "literal":
                out.append(text)
            elif text in mapping:
                out.append(str(mapping[text]))
            else:
                out.append("$" + text)
        return "".join(out)

class Formatter:
    def format(*args, **kwargs):
        fmt_string = args[0]
        rest = args[1:]
        return self.vformat(fmt_string, rest, kwargs)

    def vformat(format_string, args, kwargs):
        return format_string.format(*args, **kwargs)

    def get_value(key, args, kwargs):
        if isinstance(key, int):
            return args[key]
        return kwargs[key]

    def check_unused_args(used_args, args, kwargs):
        pass

    def format_field(value, format_spec):
        return format(value, format_spec)

    def convert_field(value, conversion):
        if conversion is null:
            return value
        if conversion == "s":
            return str(value)
        if conversion == "r":
            return repr(value)
        if conversion == "a":
            return ascii(value)
        raise ValueError("Unknown conversion specifier " + str(conversion))

__all__ = ['ascii_letters', 'ascii_lowercase', 'ascii_uppercase', 'digits', 'hexdigits', 'octdigits', 'punctuation', 'printable', 'whitespace', 'capwords', 'Template', 'Formatter']
