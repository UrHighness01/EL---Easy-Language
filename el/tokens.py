from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    # Special
    EOF = auto()
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    # Literals and identifiers
    IDENT = auto()
    NUMBER = auto()
    STRING = auto()
    BYTES = auto()  # b"..." / b'...' byte-string literal
    ISTRING = auto()
    TRUE = auto()
    FALSE = auto()
    NULL = auto()
    # Keywords
    DEF = auto()
    RETURN = auto()
    IF = auto()
    ELIF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    IN = auto()
    IS = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    BREAK = auto()
    CONTINUE = auto()
    PASS = auto()
    ASSERT = auto()
    RAISE = auto()
    DEL = auto()
    GLOBAL = auto()
    NONLOCAL = auto()
    TRY = auto()
    EXCEPT = auto()
    FINALLY = auto()
    IMPORT = auto()
    FROM = auto()
    AS = auto()
    CLASS = auto()
    WITH = auto()
    MATCH = auto()
    CASE = auto()
    ASYNC = auto()
    AWAIT = auto()
    YIELD = auto()
    LAMBDA = auto()
    # Operators and punctuators
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    SLASH2 = auto()  # //
    PERCENT = auto()
    POW = auto()  # **
    EQ = auto()
    EQEQ = auto()
    PLUSEQ = auto()
    MINUSEQ = auto()
    ARROW = auto()  # -> for function return type annotations
    STAREQ = auto()
    SLASHEQ = auto()
    SLASH2EQ = auto()
    PERCENTEQ = auto()
    POWEQ = auto()
    BANGEQ = auto()
    LT = auto()
    LTE = auto()
    GT = auto()
    GTE = auto()
    LPAREN = auto()
    RPAREN = auto()
    LBRACK = auto()
    RBRACK = auto()
    COMMA = auto()
    COLON = auto()
    WALRUS = auto()  # := (assignment expression)
    LBRACE = auto()
    RBRACE = auto()
    DOT = auto()
    ELLIPSIS = auto()
    PIPE = auto()
    PIPEEQ = auto()  # |= (dict union assignment)
    AT = auto()  # @ for decorators
    ATEQ = auto()  # @= matmul augmented assignment
    AMPERSAND = auto()  # & (bitwise AND)
    AMPERSANDEQ = auto()  # &=
    CARET = auto()  # ^ (bitwise XOR)
    CARETEQ = auto()  # ^=
    TILDE = auto()  # ~ (bitwise NOT)
    LSHIFT = auto()  # << (left shift)
    LSHIFTEQ = auto()  # <<=
    RSHIFT = auto()  # >> (right shift)
    RSHIFTEQ = auto()  # >>=


KEYWORDS = {
    "def": TokenType.DEF,
    "return": TokenType.RETURN,
    "if": TokenType.IF,
    "elif": TokenType.ELIF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "is": TokenType.IS,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,
    "pass": TokenType.PASS,
    "assert": TokenType.ASSERT,
    "raise": TokenType.RAISE,
    "del": TokenType.DEL,
    "global": TokenType.GLOBAL,
    "nonlocal": TokenType.NONLOCAL,
    "try": TokenType.TRY,
    "except": TokenType.EXCEPT,
    "finally": TokenType.FINALLY,
    "import": TokenType.IMPORT,
    "from": TokenType.FROM,
    "as": TokenType.AS,
    "class": TokenType.CLASS,
    "with": TokenType.WITH,
    "match": TokenType.MATCH,
    "case": TokenType.CASE,
    "async": TokenType.ASYNC,
    "await": TokenType.AWAIT,
    "yield": TokenType.YIELD,
    "lambda": TokenType.LAMBDA,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "null": TokenType.NULL,
}


@dataclass
class Token:
    type: TokenType
    lexeme: str
    line: int
    column: int

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.lexeme!r}, {self.line}:{self.column})"
