from el.lexer import Lexer
from el.tokens import TokenType


def test_simple_tokens():
    src = "x = 1+2\n"
    toks = Lexer(src).lex()
    types = [t.type for t in toks]
    assert types[:6] == [
        TokenType.IDENT,
        TokenType.EQ,
        TokenType.NUMBER,
        TokenType.PLUS,
        TokenType.NUMBER,
        TokenType.NEWLINE,
    ]
    assert types[-1] == TokenType.EOF
