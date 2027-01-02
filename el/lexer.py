from __future__ import annotations

from typing import List

from .tokens import Token, TokenType, KEYWORDS


class LexError(Exception):
    pass


class Lexer:
    def __init__(self, source: str):
        self.source = source.replace("\r\n", "\n").replace("\r", "\n")
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens: List[Token] = []
        self.indent_stack = [0]
        # Depth of unclosed ( [ { -- while > 0, newlines/indentation are
        # insignificant (Python-style implicit line continuation inside
        # brackets), matching how real multi-line calls/literals are
        # written throughout examples/ and el/pure_stdlib/.
        self.bracket_depth = 0

    def peek(self) -> str:
        return self.source[self.pos] if self.pos < len(self.source) else "\0"

    def advance(self) -> str:
        ch = self.peek()
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def add(self, t: TokenType, lexeme: str):
        self.tokens.append(Token(t, lexeme, self.line, self.col))

    def _check_number_not_followed_by_identifier(self, kind: str, start_line: int, start_col: int):
        # A numeric literal immediately followed by an identifier-start
        # character (no space) is ambiguous/invalid, e.g. `1or2`, `5if x`,
        # `0x1for` - matches CPython's "invalid {kind} literal" rule.
        nxt = self.peek()
        if nxt.isalpha() or nxt == "_":
            raise LexError(f"invalid {kind} literal at {start_line}:{start_col}")

    _SIMPLE_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f",
                       "0": "\0", '"': '"', "'": "'", "\\": "\\"}

    def _scan_prefixed_body(self, quote, triple, raw, interpolated, label, start_line, start_col, is_bytes=False):
        val = []
        depth = 0
        closed = False
        while True:
            c = self.peek()
            if c == "\0" or (c == "\n" and not triple):
                break
            if triple and self.source[self.pos:self.pos + 3] == quote * 3:
                if not interpolated or depth == 0:
                    self.advance(); self.advance(); self.advance()
                    closed = True
                    break
            if c == "\\" and not (interpolated and depth > 0):
                if raw:
                    # A backslash in a raw string always pairs with the
                    # character right after it as one literal unit - both
                    # are kept, and that next character never terminates
                    # the string even if it's the quote (CPython: r"\""
                    # is valid, two chars). Only treating backslash+quote
                    # or backslash+newline this way (the prior behavior)
                    # breaks on an even run of backslashes before the
                    # closing quote, e.g. r"\\" - the first backslash
                    # consumed just itself, leaving the second backslash
                    # to independently "protect" the quote right after it,
                    # so the string never saw its terminator.
                    val.append(self.advance())
                    nxt = self.peek()
                    if nxt not in ("\0",):
                        val.append(self.advance())
                    continue
                self.advance()
                esc = self.advance()
                val.append(self._read_escape(esc, start_line, start_col, is_bytes))
                continue
            if interpolated:
                if c == '\\' and depth > 0:
                    # Inside a {...} expression (not the surrounding
                    # literal text) a backslash belongs to a *nested*
                    # string literal in the expression itself (e.g.
                    # f"{'a\"b'}") - it must stay untouched here and
                    # get re-lexed/resolved later when that nested
                    # expression text is parsed as its own code,
                    # rather than being resolved as an f-string escape
                    # right now (which corrupted the expression source
                    # by consuming the backslash early, e.g. turning
                    # \" into a bare " that then looked like the
                    # string's own closing quote to the later parse).
                    val.append(self.advance())
                    if self.peek() not in ("\0", "\n"):
                        val.append(self.advance())
                    continue
                if c == '{':
                    # At the top level, '{{' is an escaped literal brace
                    # (Python f-string convention), not the start of an
                    # expression - don't let it bump the nesting depth
                    # (previously f"{{" was "unterminated" because the
                    # two braces drove depth to 2 and it never returned
                    # to 0). Keep both chars so the parser's _istring_parts
                    # sees the '{{' escape.
                    if depth == 0 and self.source[self.pos:self.pos + 2] == '{{':
                        val.append(self.advance())
                        val.append(self.advance())
                        continue
                    depth += 1
                    val.append(self.advance())
                    continue
                if c == '}':
                    if depth == 0 and self.source[self.pos:self.pos + 2] == '}}':
                        val.append(self.advance())
                        val.append(self.advance())
                        continue
                    if depth > 0:
                        depth -= 1
                    val.append(self.advance())
                    continue
                if c == quote and depth == 0:
                    self.advance()
                    closed = True
                    break
                val.append(self.advance())
                continue
            if c == quote:
                self.advance()
                closed = True
                break
            val.append(self.advance())
        if not closed:
            raise LexError(f"Unterminated {label} at {start_line}:{start_col}")
        return "".join(val)

    def _read_escape(self, esc: str, start_line: int, start_col: int, is_bytes: bool = False) -> str:
        """Resolve a single escape sequence, already past the backslash and
        its first character (`esc`). Handles \\xHH, \\uHHHH, \\UHHHHHHHH
        hex escapes and \\N{NAME} Unicode-name escapes (consuming further
        characters as needed) in addition to the simple single-character
        escapes; any other character is passed through literally (e.g.
        \\q -> q), matching the prior behavior."""
        if esc == "\n":
            # Backslash-newline line continuation inside a string literal:
            # Python removes both the backslash and the newline entirely
            # ("line1\\<newline>line2" == "line1line2"), not keeping the
            # newline (which is what falling through to the default
            # `return esc` below did). Raw strings don't reach here - their
            # scanner keeps the backslash+newline literally, matching
            # Python's r"..." behavior.
            return ""
        if esc == "x":
            hex_digits = self.peek() + (self.source[self.pos + 1] if self.pos + 1 < len(self.source) else "")
            try:
                code = int(hex_digits, 16)
            except ValueError:
                raise LexError(f"Invalid \\x escape at {start_line}:{start_col}")
            self.advance(); self.advance()
            return chr(code)
        if esc == "u" and not is_bytes:
            hex_digits = self.source[self.pos:self.pos + 4]
            if len(hex_digits) < 4:
                raise LexError(f"Invalid \\u escape at {start_line}:{start_col}")
            try:
                code = int(hex_digits, 16)
            except ValueError:
                raise LexError(f"Invalid \\u escape at {start_line}:{start_col}")
            for _ in range(4):
                self.advance()
            return chr(code)
        if esc == "U" and not is_bytes:
            hex_digits = self.source[self.pos:self.pos + 8]
            if len(hex_digits) < 8:
                raise LexError(f"Invalid \\U escape at {start_line}:{start_col}")
            try:
                code = int(hex_digits, 16)
            except ValueError:
                raise LexError(f"Invalid \\U escape at {start_line}:{start_col}")
            for _ in range(8):
                self.advance()
            return chr(code)
        if esc in "01234567":
            # Octal escape \ooo (1-3 octal digits, the first already
            # consumed as `esc`) - matching real Python's str literals,
            # which support this alongside \xHH/\uHHHH/\UHHHHHHHH.
            digits = esc
            while len(digits) < 3 and self.peek() in "01234567":
                digits += self.peek()
                self.advance()
            code = int(digits, 8)
            if is_bytes:
                # Byte-string octal escapes wrap mod 256 (CPython:
                # b"\400" == b"\x00"), unlike str literals where the same
                # escape produces the full Unicode codepoint.
                code &= 0xFF
            return chr(code)
        if esc == "N" and self.peek() == "{" and not is_bytes:
            self.advance()  # consume '{'
            name_start = self.pos
            while self.peek() not in ("}", "\0", "\n"):
                self.advance()
            if self.peek() != "}":
                raise LexError(f"Invalid \\N{{...}} escape at {start_line}:{start_col}: missing '}}'")
            name = self.source[name_start:self.pos]
            self.advance()  # consume '}'
            import unicodedata
            try:
                return unicodedata.lookup(name)
            except KeyError:
                raise LexError(f"Unknown Unicode character name {name!r} at {start_line}:{start_col}")
        return self._SIMPLE_ESCAPES.get(esc, esc)

    def lex(self) -> List[Token]:
        i = 0
        at_line_start = True
        while self.pos < len(self.source):
            if at_line_start:
                # Measure indentation; tabs advance to the next 8-column
                # tab stop (Python's rule).
                spaces = 0
                while self.peek() in (" ", "\t"):
                    if self.peek() == "\t":
                        spaces = (spaces // 8 + 1) * 8
                    else:
                        spaces += 1
                    self.advance()
                # Ignore empty lines and comments
                if self.peek() == "\n":
                    self.advance()
                    if self.bracket_depth == 0:
                        self.tokens.append(Token(TokenType.NEWLINE, "\n", self.line - 1, 1))
                    at_line_start = True
                    continue
                if self.peek() == "#":
                    # comment: skip until newline
                    while self.peek() not in ("\n", "\0"):
                        self.advance()
                    if self.peek() == "\n":
                        self.advance()
                        if self.bracket_depth == 0:
                            self.tokens.append(Token(TokenType.NEWLINE, "\n", self.line - 1, 1))
                        at_line_start = True
                        continue
                # Emit INDENT/DEDENT (suppressed while inside unclosed brackets)
                if self.peek() != "\0" and self.bracket_depth == 0:
                    current = self.indent_stack[-1]
                    if spaces > current:
                        self.indent_stack.append(spaces)
                        self.tokens.append(Token(TokenType.INDENT, "", self.line, 1))
                    else:
                        while spaces < self.indent_stack[-1]:
                            self.indent_stack.pop()
                            self.tokens.append(Token(TokenType.DEDENT, "", self.line, 1))
                    at_line_start = False
                elif self.peek() != "\0":
                    at_line_start = False

            ch = self.peek()
            if ch == "\0":
                break
            if ch == "\\":
                # Explicit line continuation: backslash immediately before a
                # newline joins the next physical line into the same
                # logical line (no NEWLINE token emitted).
                nxt = self.source[self.pos + 1 : self.pos + 2]
                if nxt == "\n":
                    self.advance()  # backslash
                    self.advance()  # newline
                    continue
                if nxt == "\r":
                    self.advance()
                    self.advance()
                    if self.peek() == "\n":
                        self.advance()
                    continue
            if ch in (" ", "\t"):
                self.advance()
                continue
            if ch == "\n":
                self.advance()
                if self.bracket_depth == 0:
                    self.tokens.append(Token(TokenType.NEWLINE, "\n", self.line - 1, 1))
                at_line_start = True
                continue
            if ch == "#":
                while self.peek() not in ("\n", "\0"):
                    self.advance()
                continue

            # Strings
            # Two-letter string prefixes (Python): rb/br raw bytes and
            # rf/fr raw f-strings.
            _prev_is_ident = (self.pos != 0 and (self.source[self.pos - 1].isalnum() or self.source[self.pos - 1] == '_'))
            if not _prev_is_ident:
                _two = self.source[self.pos:self.pos + 2].lower()
                if _two in ('rb', 'br') and self.source[self.pos + 2:self.pos + 3] in ('"', "'"):
                    self.advance(); self.advance()
                    quote = self.advance()
                    triple = self.source[self.pos:self.pos + 2] == quote * 2
                    if triple:
                        self.advance(); self.advance()
                    start_line, start_col = self.line, self.col
                    body = self._scan_prefixed_body(quote, triple, True, False, "byte string", start_line, start_col, is_bytes=True)
                    self.tokens.append(Token(TokenType.BYTES, body, start_line, start_col))
                    continue
                if _two in ('rf', 'fr') and self.source[self.pos + 2:self.pos + 3] in ('"', "'"):
                    self.advance(); self.advance()
                    quote = self.advance()
                    triple = self.source[self.pos:self.pos + 2] == quote * 2
                    if triple:
                        self.advance(); self.advance()
                    start_line, start_col = self.line, self.col
                    body = self._scan_prefixed_body(quote, triple, True, True, "interpolated string", start_line, start_col)
                    self.tokens.append(Token(TokenType.ISTRING, body, start_line, start_col))
                    continue
            # 'u'/'U' prefix: plain unicode string, same as an un-prefixed string.
            if ch in ('u', 'U') and self.source[self.pos + 1:self.pos + 2] in ('"', "'") and \
               (self.pos == 0 or not (self.source[self.pos - 1].isalnum() or self.source[self.pos - 1] == '_')):
                self.advance()
                continue
            # Interpolated strings like $"..." or $'...' or f"..." or f'...'
            # Supports embedded quotes inside expression parts { ... } by tracking brace depth.
            if (ch == '$' and self.source[self.pos + 1 : self.pos + 2] in ('"', "'")) or \
               (ch in ('f', 'F') and self.source[self.pos + 1 : self.pos + 2] in ('"', "'") and \
                (self.pos == 0 or not (self.source[self.pos - 1].isalnum() or self.source[self.pos - 1] == '_'))):
                self.advance()  # consume $ or f
                quote = self.advance()
                # Triple-quoted f/$-strings (f"""...""" or f'''...''') may
                # span multiple lines, like a plain triple-quoted string.
                triple = self.source[self.pos:self.pos + 2] == quote * 2
                if triple:
                    self.advance(); self.advance()
                start_line, start_col = self.line, self.col
                val = []
                depth = 0  # brace nesting depth for {...} expression segments
                closed = False
                while True:
                    c = self.peek()
                    if c == "\0" or (c == "\n" and not triple):
                        raise LexError(f"Unterminated interpolated string at {start_line}:{start_col}")
                    if c == "\n":
                        val.append(self.advance())
                        continue
                    if c == "\\" and depth > 0:
                        # Inside a {...} expression segment, a backslash
                        # belongs to a nested string literal in the
                        # expression itself (e.g. f"{'a\"b'}") - leave it
                        # untouched so it's re-lexed/resolved later when
                        # that expression text is parsed as its own
                        # code, rather than resolving it as an f-string
                        # escape right now (which corrupted the
                        # expression source, e.g. turning \" into a bare
                        # " that then looked like the string's own
                        # closing quote).
                        val.append(self.advance())
                        if self.peek() not in ("\0",):
                            val.append(self.advance())
                        continue
                    if c == "\\":
                        self.advance()
                        esc = self.advance()
                        val.append(self._read_escape(esc, start_line, start_col))
                        continue
                    # Track braces so quotes inside { ... } don't terminate the outer string
                    if c == '{':
                        # Top-level '{{' is an escaped literal brace (Python
                        # f-string convention), not an expression start -
                        # don't bump the depth (f"{{" previously failed with
                        # "Unterminated interpolated string" because the
                        # pair drove depth to 2 and it never returned to 0).
                        if depth == 0 and self.source[self.pos:self.pos + 2] == '{{':
                            val.append(self.advance())
                            val.append(self.advance())
                            continue
                        depth += 1
                        val.append(self.advance())
                        continue
                    if c == '}':
                        if depth == 0 and self.source[self.pos:self.pos + 2] == '}}':
                            val.append(self.advance())
                            val.append(self.advance())
                            continue
                        if depth > 0:
                            depth -= 1
                        val.append(self.advance())
                        continue
                    # Only terminate on quote when not in an expression segment
                    if c == quote and depth == 0:
                        if triple:
                            if self.source[self.pos:self.pos + 3] == quote * 3:
                                self.advance(); self.advance(); self.advance()
                                closed = True
                                break
                            val.append(self.advance())
                            continue
                        self.advance()
                        closed = True
                        break
                    val.append(self.advance())
                if not closed:
                    raise LexError(f"Unterminated interpolated string at {start_line}:{start_col}")
                # Store raw content; parser will split into literals and {expr} parts
                self.tokens.append(Token(TokenType.ISTRING, "".join(val), start_line, start_col))
                continue

            # Raw strings: r"..." / r'...' -- no escape processing at all,
            # except a backslash directly before the closing quote still
            # consumes it (so the string can still end properly), matching
            # Python's raw-string rule. Common for regex patterns / paths.
            # Byte-string literals: b"..." / b'...' -- same escape rules as
            # a plain string, but produces a `bytes` value (ASCII-only
            # content, matching Python's b"..." restriction).
            if ch in ('b', 'B') and self.source[self.pos + 1:self.pos + 2] in ('"', "'") and \
               (self.pos == 0 or not (self.source[self.pos - 1].isalnum() or self.source[self.pos - 1] == '_')):
                self.advance()  # consume b/B
                quote = self.advance()
                triple = self.source[self.pos:self.pos + 2] == quote * 2
                if triple:
                    self.advance(); self.advance()
                start_line, start_col = self.line, self.col
                body = self._scan_prefixed_body(quote, triple, False, False, "byte string", start_line, start_col, is_bytes=True)
                self.tokens.append(Token(TokenType.BYTES, body, start_line, start_col))
                continue

            if ch in ('r', 'R') and self.source[self.pos + 1:self.pos + 2] in ('"', "'") and \
               (self.pos == 0 or not (self.source[self.pos - 1].isalnum() or self.source[self.pos - 1] == '_')):
                self.advance()  # consume r/R
                quote = self.advance()
                triple = self.source[self.pos:self.pos + 2] == quote * 2
                if triple:
                    self.advance(); self.advance()
                start_line, start_col = self.line, self.col
                body = self._scan_prefixed_body(quote, triple, True, False, "string", start_line, start_col)
                self.tokens.append(Token(TokenType.STRING, body, start_line, start_col))
                continue

            # Triple-quoted strings: """...""" or '''...''' -- may span
            # multiple lines; embedded newlines are literal content, not
            # line structure (no NEWLINE/INDENT/DEDENT for them).
            if ch in ('"', "'") and self.source[self.pos:self.pos + 3] == ch * 3:
                quote = ch
                start_line, start_col = self.line, self.col
                self.advance(); self.advance(); self.advance()
                val = []
                closed = False
                while self.peek() != "\0":
                    if self.source[self.pos:self.pos + 3] == quote * 3:
                        self.advance(); self.advance(); self.advance()
                        closed = True
                        break
                    c = self.peek()
                    if c == "\\":
                        self.advance()
                        esc = self.advance()
                        val.append(self._read_escape(esc, start_line, start_col))
                        continue
                    val.append(self.advance())
                if not closed:
                    raise LexError(f"Unterminated triple-quoted string at {start_line}:{start_col}")
                self.tokens.append(Token(TokenType.STRING, "".join(val), start_line, start_col))
                continue

            if ch in ('"', "'"):
                quote = self.advance()
                start_line, start_col = self.line, self.col
                val = []
                while True:
                    c = self.peek()
                    if c == "\0" or c == "\n":
                        raise LexError(f"Unterminated string at {start_line}:{start_col}")
                    if c == "\\":
                        self.advance()
                        esc = self.advance()
                        val.append(self._read_escape(esc, start_line, start_col))
                        continue
                    if c == quote:
                        self.advance()
                        break
                    val.append(self.advance())
                self.tokens.append(Token(TokenType.STRING, "".join(val), start_line, start_col))
                continue

            # Numbers (int, float, binary, octal, hex)
            if ch.isdigit():
                start_line, start_col = self.line, self.col
                num = []

                # Check for special number prefixes (0b, 0o, 0x)
                if ch == "0" and self.pos + 1 < len(self.source):
                    next_ch = self.source[self.pos + 1].lower()

                    # Binary literal: 0b1010 (a single underscore may
                    # immediately follow the prefix, e.g. 0b_1010, matching
                    # real Python's grammar)
                    if next_ch == "b":
                        num.append(self.advance())  # '0'
                        num.append(self.advance())  # 'b'
                        if self.peek() == "_":
                            self.advance()
                        if not self.peek() in "01":
                            raise LexError(f"Invalid binary literal at {start_line}:{start_col}")
                        while self.peek() in "01_":
                            if self.peek() != "_":
                                num.append(self.advance())
                            else:
                                self.advance()
                        self._check_number_not_followed_by_identifier("binary", start_line, start_col)
                        self.tokens.append(Token(TokenType.NUMBER, "".join(num), start_line, start_col))
                        continue

                    # Octal literal: 0o755 (a single underscore may
                    # immediately follow the prefix, e.g. 0o_17)
                    elif next_ch == "o":
                        num.append(self.advance())  # '0'
                        num.append(self.advance())  # 'o'
                        if self.peek() == "_":
                            self.advance()
                        if not self.peek() in "01234567":
                            raise LexError(f"Invalid octal literal at {start_line}:{start_col}")
                        while self.peek() in "01234567_":
                            if self.peek() != "_":
                                num.append(self.advance())
                            else:
                                self.advance()
                        self._check_number_not_followed_by_identifier("octal", start_line, start_col)
                        self.tokens.append(Token(TokenType.NUMBER, "".join(num), start_line, start_col))
                        continue

                    # Hexadecimal literal: 0xFF (a single underscore may
                    # immediately follow the prefix, e.g. 0x_FF)
                    elif next_ch == "x":
                        num.append(self.advance())  # '0'
                        num.append(self.advance())  # 'x'
                        if self.peek() == "_":
                            self.advance()
                        if not self.peek().lower() in "0123456789abcdef":
                            raise LexError(f"Invalid hexadecimal literal at {start_line}:{start_col}")
                        while self.peek().lower() in "0123456789abcdef_":
                            if self.peek() != "_":
                                num.append(self.advance())
                            else:
                                self.advance()
                        self._check_number_not_followed_by_identifier("hexadecimal", start_line, start_col)
                        self.tokens.append(Token(TokenType.NUMBER, "".join(num), start_line, start_col))
                        continue

                # Regular decimal number (int or float) with optional underscore separators
                while self.peek().isdigit() or self.peek() == "_":
                    if self.peek() != "_":
                        num.append(self.advance())
                    else:
                        self.advance()
                # Fractional part: `1.5`, or a trailing dot `1.` (Python
                # accepts both; `1.` is only ambiguous with `..`/ellipsis).
                if self.peek() == "." and self.source[self.pos + 1 : self.pos + 2] != ".":
                    num.append(self.advance())
                    while self.peek().isdigit() or self.peek() == "_":
                        if self.peek() != "_":
                            num.append(self.advance())
                        else:
                            self.advance()
                # Scientific notation exponent: 1e10, 1e-10, 1.5E+3
                if self.peek().lower() == "e":
                    exp_pos = self.pos
                    look = exp_pos + 1
                    if look < len(self.source) and self.source[look] in "+-":
                        look += 1
                    if look < len(self.source) and self.source[look].isdigit():
                        num.append(self.advance())  # 'e'/'E'
                        if self.peek() in "+-":
                            num.append(self.advance())
                        while self.peek().isdigit() or self.peek() == "_":
                            if self.peek() != "_":
                                num.append(self.advance())
                            else:
                                self.advance()
                # Imaginary literal suffix: 4j, 3.14j, 1e10j
                if self.peek().lower() == "j":
                    num.append(self.advance())
                self._check_number_not_followed_by_identifier("decimal", start_line, start_col)
                self.tokens.append(Token(TokenType.NUMBER, "".join(num), start_line, start_col))
                continue

            # Leading-dot float literals: `.5`, `.5e2`, `.5j`
            if ch == "." and self.source[self.pos + 1 : self.pos + 2].isdigit():
                start_line, start_col = self.line, self.col
                num = [self.advance()]  # '.'
                while self.peek().isdigit() or self.peek() == "_":
                    if self.peek() != "_":
                        num.append(self.advance())
                    else:
                        self.advance()
                if self.peek().lower() == "e":
                    exp_pos = self.pos
                    look = exp_pos + 1
                    if look < len(self.source) and self.source[look] in "+-":
                        look += 1
                    if look < len(self.source) and self.source[look].isdigit():
                        num.append(self.advance())
                        if self.peek() in "+-":
                            num.append(self.advance())
                        while self.peek().isdigit() or self.peek() == "_":
                            if self.peek() != "_":
                                num.append(self.advance())
                            else:
                                self.advance()
                if self.peek().lower() == "j":
                    num.append(self.advance())
                self._check_number_not_followed_by_identifier("decimal", start_line, start_col)
                self.tokens.append(Token(TokenType.NUMBER, "".join(num), start_line, start_col))
                continue

            # Identifiers / keywords
            if ch.isalpha() or ch == "_":
                start_line, start_col = self.line, self.col
                ident = []
                while self.peek().isalnum() or self.peek() == "_":
                    ident.append(self.advance())
                word = "".join(ident)
                ttype = KEYWORDS.get(word, TokenType.IDENT)
                self.tokens.append(Token(ttype, word, start_line, start_col))
                continue

            # Operators and punctuators
            start_line, start_col = self.line, self.col
            if ch == "+":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.PLUSEQ, "+=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.PLUS, "+", start_line, start_col))
                continue
            if ch == "-":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.MINUSEQ, "-=", start_line, start_col))
                elif self.peek() == ">":
                    self.advance(); self.tokens.append(Token(TokenType.ARROW, "->", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.MINUS, "-", start_line, start_col))
                continue
            if ch == "*":
                self.advance()
                if self.peek() == "*":
                    self.advance()
                    if self.peek() == "=":
                        self.advance(); self.tokens.append(Token(TokenType.POWEQ, "**=", start_line, start_col))
                    else:
                        self.tokens.append(Token(TokenType.POW, "**", start_line, start_col))
                elif self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.STAREQ, "*=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.STAR, "*", start_line, start_col))
                continue
            if ch == "/":
                self.advance()
                if self.peek() == "/":
                    self.advance()
                    if self.peek() == "=":
                        self.advance(); self.tokens.append(Token(TokenType.SLASH2EQ, "//=", start_line, start_col))
                    else:
                        self.tokens.append(Token(TokenType.SLASH2, "//", start_line, start_col))
                elif self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.SLASHEQ, "/=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.SLASH, "/", start_line, start_col))
                continue
            if ch == "%":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.PERCENTEQ, "%=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.PERCENT, "%", start_line, start_col))
                continue
            if ch == "=":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.EQEQ, "==", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.EQ, "=", start_line, start_col))
                continue
            if ch == "!":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.BANGEQ, "!=", start_line, start_col))
                else:
                    raise LexError(f"Unexpected '!' at {start_line}:{start_col}")
                continue
            if ch == "<":
                self.advance()
                if self.peek() == "<":
                    self.advance()
                    if self.peek() == "=":
                        self.advance(); self.tokens.append(Token(TokenType.LSHIFTEQ, "<<=", start_line, start_col))
                    else:
                        self.tokens.append(Token(TokenType.LSHIFT, "<<", start_line, start_col))
                elif self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.LTE, "<=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.LT, "<", start_line, start_col))
                continue
            if ch == ">":
                self.advance()
                if self.peek() == ">":
                    self.advance()
                    if self.peek() == "=":
                        self.advance(); self.tokens.append(Token(TokenType.RSHIFTEQ, ">>=", start_line, start_col))
                    else:
                        self.tokens.append(Token(TokenType.RSHIFT, ">>", start_line, start_col))
                elif self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.GTE, ">=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.GT, ">", start_line, start_col))
                continue
            if ch == "(":
                self.advance(); self.bracket_depth += 1
                self.tokens.append(Token(TokenType.LPAREN, "(", start_line, start_col)); continue
            if ch == ")":
                self.advance(); self.bracket_depth = max(0, self.bracket_depth - 1)
                self.tokens.append(Token(TokenType.RPAREN, ")", start_line, start_col)); continue
            if ch == "[":
                self.advance(); self.bracket_depth += 1
                self.tokens.append(Token(TokenType.LBRACK, "[", start_line, start_col)); continue
            if ch == "]":
                self.advance(); self.bracket_depth = max(0, self.bracket_depth - 1)
                self.tokens.append(Token(TokenType.RBRACK, "]", start_line, start_col)); continue
            if ch == "{":
                self.advance(); self.bracket_depth += 1
                self.tokens.append(Token(TokenType.LBRACE, "{", start_line, start_col)); continue
            if ch == "}":
                self.advance(); self.bracket_depth = max(0, self.bracket_depth - 1)
                self.tokens.append(Token(TokenType.RBRACE, "}", start_line, start_col)); continue
            if ch == ",":
                self.advance(); self.tokens.append(Token(TokenType.COMMA, ",", start_line, start_col)); continue
            if ch == ";":
                # Statement separator ("a = 1; b = 2"): emit the same
                # NEWLINE token a real line break would, so the parser's
                # existing statement-splitting logic handles it for
                # free - previously unhandled entirely ("Unexpected
                # character ';'"), even though it's common in idioms
                # like `setup(); teardown()` on one line.
                self.advance()
                self.tokens.append(Token(TokenType.NEWLINE, ";", start_line, start_col))
                continue
            if ch == ":":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.WALRUS, ":=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.COLON, ":", start_line, start_col))
                continue
            if ch == ".":
                self.advance()
                if self.peek() == "." and self.source[self.pos + 1 : self.pos + 2] == ".":
                    self.advance(); self.advance()
                    self.tokens.append(Token(TokenType.ELLIPSIS, "...", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.DOT, ".", start_line, start_col))
                continue
            if ch == "|":
                self.advance()
                if self.peek() == "=":
                    self.advance()
                    self.tokens.append(Token(TokenType.PIPEEQ, "|=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.PIPE, "|", start_line, start_col))
                continue
            if ch == "@":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.ATEQ, "@=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.AT, "@", start_line, start_col))
                continue
            if ch == "&":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.AMPERSANDEQ, "&=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.AMPERSAND, "&", start_line, start_col))
                continue
            if ch == "^":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.CARETEQ, "^=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.CARET, "^", start_line, start_col))
                continue
            if ch == "~":
                self.advance(); self.tokens.append(Token(TokenType.TILDE, "~", start_line, start_col)); continue

            raise LexError(f"Unexpected character {ch!r} at {start_line}:{start_col}")

        # Close out any dedents at EOF
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(Token(TokenType.DEDENT, "", self.line, 1))
        self.tokens.append(Token(TokenType.EOF, "", self.line, self.col))
        return self.tokens
