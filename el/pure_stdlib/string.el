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

__all__ = ['ascii_letters', 'ascii_lowercase', 'ascii_uppercase', 'digits', 'hexdigits', 'octdigits', 'punctuation', 'printable', 'whitespace', 'capwords']
