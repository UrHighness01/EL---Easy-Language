# Pure EL shlex module — shell-like string splitting/quoting, no Python FFI
#
# Mirrors the behavior of Python's shlex.split/quote/join in posix mode
# (the only mode el/stdlib/shlex.py's callers actually use).

_SAFE_SYMBOLS = "@%+=:,./-_"

def _is_safe_char(ch):
    if isalpha(ch) or isdigit(ch):
        return true
    return ch in _SAFE_SYMBOLS

def _is_whitespace(ch):
    return ch == " " or ch == "\t" or ch == "\n" or ch == "\r"

def split(s, comments=false, posix=true):
    text = str(s)
    n = len(text)
    tokens = []
    cur = ""
    have_token = false
    i = 0
    while i < n:
        ch = text[i]
        if comments and ch == "#":
            if have_token:
                tokens = append(tokens, cur)
                cur = ""
                have_token = false
            j = i
            while j < n and text[j] != "\n":
                j = j + 1
            i = j
        elif _is_whitespace(ch):
            if have_token:
                tokens = append(tokens, cur)
                cur = ""
                have_token = false
            i = i + 1
        elif ch == "'":
            have_token = true
            i = i + 1
            j = i
            closed = false
            while j < n:
                if text[j] == "'":
                    closed = true
                    break
                j = j + 1
            if not closed:
                raise "ValueError: No closing quotation"
            cur = cur + text[i:j]
            i = j + 1
        elif ch == "\"":
            have_token = true
            i = i + 1
            closed = false
            while i < n:
                c2 = text[i]
                if c2 == "\"":
                    closed = true
                    i = i + 1
                    break
                elif c2 == "\\" and i + 1 < n and (text[i + 1] == "\\" or text[i + 1] == "\""):
                    cur = cur + text[i + 1]
                    i = i + 2
                else:
                    cur = cur + c2
                    i = i + 1
            if not closed:
                raise "ValueError: No closing quotation"
        elif ch == "\\":
            have_token = true
            if i + 1 >= n:
                raise "ValueError: No escaped character"
            cur = cur + text[i + 1]
            i = i + 2
        else:
            have_token = true
            cur = cur + ch
            i = i + 1
    if have_token:
        tokens = append(tokens, cur)
    return tokens

def quote(s):
    text = str(s)
    if text == "":
        return "''"
    i = 0
    all_safe = true
    while i < len(text):
        if not _is_safe_char(text[i]):
            all_safe = false
            break
        i = i + 1
    if all_safe:
        return text
    escaped = replace(text, "'", "'\"'\"'")
    return "'" + escaped + "'"

class shlex:
    # A simplified stand-in for Python's shlex.shlex class: tokenizes
    # the whole `instream` string up front (via this module's own
    # split()) rather than truly incrementally character-by-character,
    # which covers the common usage (construct, then call get_token()
    # repeatedly or iterate) without reimplementing the full streaming
    # state machine. push_source() is correspondingly simplified to
    # "discard cached tokens and retokenize from the new source" rather
    # than true nested-stream-stack support.
    def __init__(instream="", infile=null, posix=false, punctuation_chars=false):
        self.instream = instream
        self.infile = infile
        self.posix = posix
        self.punctuation_chars = punctuation_chars
        self.whitespace = " \t\r\n"
        self.quotes = "'" + chr(34)
        self.commenters = "#"
        self.wordchars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
        self.whitespace_split = false
        self.eof = null if posix else ""
        self.lineno = 1
        self.token = ""
        self._tokens = null
        self._pos = 0
        self._pushback = []

    def _ensure_tokenized():
        if self._tokens is null:
            self._tokens = split(self.instream, self.commenters != "", self.posix)
            self._pos = 0

    def get_token():
        if len(self._pushback) > 0:
            return self._pushback.pop()
        self._ensure_tokenized()
        if self._pos >= len(self._tokens):
            return self.eof
        tok = self._tokens[self._pos]
        self._pos = self._pos + 1
        return tok

    def read_token():
        return self.get_token()

    def push_token(tok):
        self._pushback.append(tok)

    def push_source(newstream, newfile=null):
        self.instream = newstream
        self.infile = newfile
        self._tokens = null
        self._pos = 0

    def get_eof():
        return self.eof

    def __iter__():
        return self

    def __next__():
        tok = self.get_token()
        if tok is self.eof:
            raise StopIteration()
        return tok

def join(tokens):
    result = ""
    i = 0
    while i < len(tokens):
        if i > 0:
            result = result + " "
        result = result + quote(tokens[i])
        i = i + 1
    return result
