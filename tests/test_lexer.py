from el.lexer import Lexer
from el.parser import Parser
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


def test_newline_suppressed_inside_parens():
    src = "f(1,\n  2)\n"
    toks = Lexer(src).lex()
    types = [t.type for t in toks]
    # no NEWLINE/INDENT/DEDENT tokens should appear while inside the
    # unclosed call parens -- only the trailing one after the closing ')'
    assert TokenType.INDENT not in types
    assert TokenType.DEDENT not in types
    assert types.count(TokenType.NEWLINE) == 1


def test_newline_suppressed_inside_brackets_and_braces():
    for src in ["x = [1,\n     2]\n", "x = {1: 2,\n     3: 4}\n"]:
        toks = Lexer(src).lex()
        types = [t.type for t in toks]
        assert TokenType.INDENT not in types
        assert TokenType.DEDENT not in types
        assert types.count(TokenType.NEWLINE) == 1


def test_multiline_call_parses_and_runs():
    # Previously: "Unexpected token NEWLINE" -- EL had no Python-style
    # implicit line continuation inside unclosed brackets at all.
    code = """def add(a, b):
    return a + b

r = add(
    1,
    2
)
"""
    toks = Lexer(code).lex()
    ast = Parser(toks).parse()
    from el.interpreter import Interpreter
    interp = Interpreter()
    interp.exec(ast)
    assert interp.env.values["r"] == 3


def test_multiline_dict_literal_parses():
    code = 'x = {"a": 1,\n     "b": 2}\n'
    toks = Lexer(code).lex()
    ast = Parser(toks).parse()
    from el.interpreter import Interpreter
    interp = Interpreter()
    interp.exec(ast)
    assert interp.env.values["x"] == {"a": 1, "b": 2}


def test_nested_brackets_track_depth_correctly():
    # depth must return to 0 after the inner ) closes, so the outer ]'s
    # own newline suppression isn't accidentally left permanently on, and
    # a normal statement after the closing ] still gets its own NEWLINE.
    code = """def f(a, b):
    return a + b

x = [f(1,
       2),
     3]
y = 9
"""
    toks = Lexer(code).lex()
    ast = Parser(toks).parse()
    from el.interpreter import Interpreter
    interp = Interpreter()
    interp.exec(ast)
    assert interp.env.values["x"] == [3, 3]
    assert interp.env.values["y"] == 9
