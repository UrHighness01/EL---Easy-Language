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

    def lex(self) -> List[Token]:
        i = 0
        at_line_start = True
        while self.pos < len(self.source):
            if at_line_start:
                # Measure indentation (spaces only for simplicity)
                spaces = 0
                while self.peek() == " ":
                    self.advance()
                    spaces += 1
                # Ignore empty lines and comments
                if self.peek() == "\n":
                    self.advance()
                    self.tokens.append(Token(TokenType.NEWLINE, "\n", self.line - 1, 1))
                    at_line_start = True
                    continue
                if self.peek() == "#":
                    # comment: skip until newline
                    while self.peek() not in ("\n", "\0"):
                        self.advance()
                    if self.peek() == "\n":
                        self.advance()
                        self.tokens.append(Token(TokenType.NEWLINE, "\n", self.line - 1, 1))
                        at_line_start = True
                        continue
                # Emit INDENT/DEDENT
                if self.peek() != "\0":
                    current = self.indent_stack[-1]
                    if spaces > current:
                        self.indent_stack.append(spaces)
                        self.tokens.append(Token(TokenType.INDENT, "", self.line, 1))
                    else:
                        while spaces < self.indent_stack[-1]:
                            self.indent_stack.pop()
                            self.tokens.append(Token(TokenType.DEDENT, "", self.line, 1))
                    at_line_start = False

            ch = self.peek()
            if ch == "\0":
                break
            if ch == " ":
                self.advance()
                continue
            if ch == "\n":
                self.advance()
                self.tokens.append(Token(TokenType.NEWLINE, "\n", self.line - 1, 1))
                at_line_start = True
                continue
            if ch == "#":
                while self.peek() not in ("\n", "\0"):
                    self.advance()
                continue

            # Strings
            # Interpolated strings like $"..." or $'...' or f"..." or f'...'
            # Supports embedded quotes inside expression parts { ... } by tracking brace depth.
            if (ch == '$' and self.source[self.pos + 1 : self.pos + 2] in ('"', "'")) or \
               (ch == 'f' and self.source[self.pos + 1 : self.pos + 2] in ('"', "'") and \
                (self.pos == 0 or not self.source[self.pos - 1].isalnum())):
                self.advance()  # consume $ or f
                quote = self.advance()
                start_line, start_col = self.line, self.col
                val = []
                depth = 0  # brace nesting depth for {...} expression segments
                while True:
                    c = self.peek()
                    if c == "\0" or c == "\n":
                        raise LexError(f"Unterminated interpolated string at {start_line}:{start_col}")
                    if c == "\\":
                        self.advance()
                        esc = self.advance()
                        maps = {"n": "\n", "t": "\t", '"': '"', "'": "'", "\\": "\\"}
                        val.append(maps.get(esc, esc))
                        continue
                    # Track braces so quotes inside { ... } don't terminate the outer string
                    if c == '{':
                        depth += 1
                        val.append(self.advance())
                        continue
                    if c == '}':
                        if depth > 0:
                            depth -= 1
                        val.append(self.advance())
                        continue
                    # Only terminate on quote when not in an expression segment
                    if c == quote and depth == 0:
                        self.advance()
                        break
                    val.append(self.advance())
                # Store raw content; parser will split into literals and {expr} parts
                self.tokens.append(Token(TokenType.ISTRING, "".join(val), start_line, start_col))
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
                        maps = {"n": "\n", "t": "\t", '"': '"', "'": "'", "\\": "\\"}
                        val.append(maps.get(esc, esc))
                        continue
                    if c == quote:
                        self.advance()
                        break
                    val.append(self.advance())
                self.tokens.append(Token(TokenType.STRING, "".join(val), start_line, start_col))
                continue

            # Numbers (int or float)
            if ch.isdigit():
                start_line, start_col = self.line, self.col
                num = []
                while self.peek().isdigit():
                    num.append(self.advance())
                if self.peek() == "." and self.source[self.pos + 1 : self.pos + 2].isdigit():
                    num.append(self.advance())
                    while self.peek().isdigit():
                        num.append(self.advance())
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
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.LTE, "<=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.LT, "<", start_line, start_col))
                continue
            if ch == ">":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.GTE, ">=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.GT, ">", start_line, start_col))
                continue
            if ch == "(":
                self.advance(); self.tokens.append(Token(TokenType.LPAREN, "(", start_line, start_col)); continue
            if ch == ")":
                self.advance(); self.tokens.append(Token(TokenType.RPAREN, ")", start_line, start_col)); continue
            if ch == "[":
                self.advance(); self.tokens.append(Token(TokenType.LBRACK, "[", start_line, start_col)); continue
            if ch == "]":
                self.advance(); self.tokens.append(Token(TokenType.RBRACK, "]", start_line, start_col)); continue
            if ch == "{":
                self.advance(); self.tokens.append(Token(TokenType.LBRACE, "{", start_line, start_col)); continue
            if ch == "}":
                self.advance(); self.tokens.append(Token(TokenType.RBRACE, "}", start_line, start_col)); continue
            if ch == ",":
                self.advance(); self.tokens.append(Token(TokenType.COMMA, ",", start_line, start_col)); continue
            if ch == ":":
                self.advance()
                if self.peek() == "=":
                    self.advance(); self.tokens.append(Token(TokenType.WALRUS, ":=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.COLON, ":", start_line, start_col))
                continue
            if ch == ".":
                self.advance(); self.tokens.append(Token(TokenType.DOT, ".", start_line, start_col)); continue
            if ch == "|":
                self.advance()
                if self.peek() == "=":
                    self.advance()
                    self.tokens.append(Token(TokenType.PIPEEQ, "|=", start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.PIPE, "|", start_line, start_col))
                continue
            if ch == "@":
                self.advance(); self.tokens.append(Token(TokenType.AT, "@", start_line, start_col)); continue

            raise LexError(f"Unexpected character {ch!r} at {start_line}:{start_col}")

        # Close out any dedents at EOF
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(Token(TokenType.DEDENT, "", self.line, 1))
        self.tokens.append(Token(TokenType.EOF, "", self.line, self.col))
        return self.tokens
