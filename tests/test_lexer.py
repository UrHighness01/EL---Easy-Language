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


def _run(code):
    from el.interpreter import Interpreter
    toks = Lexer(code).lex()
    ast = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_scientific_notation_literals():
    # Previously: "1e-10" lexed as NUMBER(1), IDENT(e), MINUS, NUMBER(10)
    # -- completely mis-tokenized, not just unsupported.
    env = _run("""
a = 1e10
b = 1e-10
c = 1.5e3
d = 2.5E-2
e = 1.0 + 1e-10
""")
    assert env["a"] == 1e10
    assert env["b"] == 1e-10
    assert env["c"] == 1.5e3
    assert env["d"] == 2.5e-2
    assert env["e"] == 1.0 + 1e-10
    assert isinstance(env["a"], float)
    assert isinstance(env["b"], float)


def test_hex_literal_with_e_digit_not_mistaken_for_exponent():
    env = _run("x = 0xE5\n")
    assert env["x"] == 0xE5
    assert isinstance(env["x"], int)


def test_scientific_notation_requires_digit_after_e():
    # "e" not followed by a (possibly signed) digit must not be consumed
    # as an exponent -- e.g. "1e" alone, or "1e+" with nothing after. Real
    # Python then rejects the number-immediately-followed-by-identifier
    # sequence outright ("invalid decimal literal"), rather than silently
    # tokenizing "1" and a separate "e" identifier.
    import pytest
    from el.lexer import LexError
    with pytest.raises(LexError):
        Lexer("x = 1e\n").lex()


def test_triple_quoted_string_spans_multiple_lines():
    # Previously: genuinely multi-line \"\"\"...\"\"\" raised "Unterminated
    # string" outright. A single-line \"\"\"docstring\"\"\" happened to
    # "work" only by accident (three adjacent no-op string-literal
    # statements), which is not real triple-quote semantics.
    env = _run('x = """hello\nworld"""\n')
    assert env["x"] == "hello\nworld"


def test_triple_single_quoted_string_spans_multiple_lines():
    env = _run("x = '''a\nb\nc'''\n")
    assert env["x"] == "a\nb\nc"


def test_triple_quoted_string_as_function_docstring():
    env = _run('''def f():
    """Multi-line
    docstring."""
    return 1

r = f()
''')
    assert env["r"] == 1


def test_triple_quoted_string_with_escapes():
    env = _run('x = """line1\\nline2\\ttabbed"""\n')
    assert env["x"] == "line1\nline2\ttabbed"


def test_triple_quoted_string_inside_parens_no_spurious_tokens():
    # Embedded newlines inside the string must not be mistaken for
    # statement-separating NEWLINE tokens.
    toks = Lexer('x = ("""a\nb""")\n').lex()
    types = [t.type for t in toks]
    assert types.count(TokenType.NEWLINE) == 1


def test_unterminated_triple_quoted_string_raises():
    import pytest
    from el.lexer import LexError
    with pytest.raises(LexError):
        Lexer('x = """never closed\n').lex()


def test_octal_escape_in_string():
    """Regression test: \\ooo octal escapes (1-3 octal digits) were
    entirely unhandled - a string like "\\101\\102" passed through
    completely literally as "101102" instead of resolving to "AB"
    (octal 101 = 65 = 'A', octal 102 = 66 = 'B'), matching real
    Python's str literal support for this escape alongside \\xHH.
    """
    env = _run('x = "\\101\\102"\n')
    assert env["x"] == "AB"


def test_octal_escape_short_forms():
    env = _run('x = "\\0" + "\\7" + "\\12"\n')
    assert env["x"] == "\x00\x07\n"


def test_octal_escape_stops_after_three_digits():
    env = _run('x = "\\1019"\n')
    assert env["x"] == "A9"


def test_fstring_escaped_quote_in_nested_string_literal():
    """Regression test: an escaped quote char matching the OUTER
    f-string's quote, inside a nested string literal within an
    expression segment (e.g. f"{'quote: \\"hi\\"'}") crashed with
    "Unterminated string" - the outer scan resolved \\" to a bare "
    too early (corrupting the expression's own source text before it
    was re-lexed), and separately, the format-spec colon-detector
    didn't skip over quoted substrings, so a literal ':' inside a
    nested string (e.g. f"{'a:b'}") was wrongly treated as the
    expression/format-spec separator.
    """
    env = _run('x = f"{\'quote: \\"hi\\"\'}"\n')
    assert env["x"] == 'quote: "hi"'


def test_fstring_colon_inside_nested_string_not_treated_as_format_spec():
    env = _run("x = f\"{'a:b'}\"\n")
    assert env["x"] == "a:b"


def test_hex_escape_in_string():
    env = _run('x = "\\x41\\x42\\x0b"\n')
    assert env["x"] == "AB\x0b"


def test_unicode_escape_in_string():
    env = _run('x = "caf\\u00e9"\n')
    assert env["x"] == "café"


def test_hex_escape_in_fstring():
    env = _run('x = f"a\\x41b"\n')
    assert env["x"] == "aAb"


def test_hex_escape_in_triple_quoted_string():
    env = _run('x = """\\x41\\x42"""\n')
    assert env["x"] == "AB"


def test_invalid_hex_escape_raises():
    import pytest
    from el.lexer import LexError
    with pytest.raises(LexError):
        Lexer('x = "\\xZZ"\n').lex()


def test_big_unicode_escape_in_string():
    """\\UHHHHHHHH (8 hex digits, for codepoints above the BMP, e.g.
    emoji) wasn't handled at all - only \\uHHHH (4 digits) was - so it
    passed through completely literally as the letter U followed by
    the raw hex digits instead of resolving to the character.
    """
    env = _run('x = "\\U0001F600"\n')
    assert env["x"] == "\U0001F600"


def test_named_unicode_escape_in_string():
    """\\N{NAME} wasn't handled at all, passing through literally as
    "N{NAME}" instead of resolving via unicodedata.lookup(), unlike
    \\x/\\u/\\U.
    """
    env = _run('x = "\\N{BULLET}"\n')
    assert env["x"] == "\N{BULLET}"


def test_named_unicode_escape_unknown_name_raises():
    import pytest
    from el.lexer import LexError
    with pytest.raises(LexError):
        Lexer('x = "\\N{NOT_A_REAL_UNICODE_NAME_XYZ}"\n').lex()


def test_named_and_big_unicode_escape_untouched_in_raw_string():
    env = _run('x = r"\\N{BULLET}\\U0001F600"\n')
    assert env["x"] == "\\N{BULLET}\\U0001F600"


def test_combined_string_prefixes_and_unicode_prefix():
    # Regression test: Python two-letter prefixes (rb/br raw bytes,
    # rf/fr raw f-strings) and the u/u string prefix weren't recognized
    # by the lexer - e.g. rb"..." lexed as ident 'rb' + string.
    env = _run(
        'a = rb"a\\nb"\n'
        'b = br"a\\nb"\n'
        'c = r"\\t"\n'
        'd = u"abc"\n'
        'x = 5\n'
        'e = rf"path\\n{x}"\n'
        'f = fr"raw\\t{x+1}"\n'
        'g = F"{x+1}"\n'
    )
    assert env["a"] == b"a\\nb"
    assert env["b"] == b"a\\nb"
    assert env["c"] == "\\t"
    assert env["d"] == "abc"
    assert env["e"] == "path\\n5"
    assert env["f"] == "raw\\t6"
    assert env["g"] == "6"


def test_triple_quoted_prefixed_strings():
    # Regression test: triple-quoted b/r/rb/rf strings failed to lex.
    env = _run(
        'a = b"""multi\nline"""\n'
        'b = r"""a\\nb"""\n'
        'c = rb"""a\\nb"""\n'
        'x = 7\n'
        'd = rf"""l1\\n{x}\nl2"""\n'
    )
    assert env["a"] == b"multi\nline"
    assert env["b"] == "a\\nb"
    assert env["c"] == b"a\\nb"
    assert env["d"] == "l1\\n7\nl2"


def test_leading_and_trailing_dot_float_literals():
    # Regression test: `.5` lexed as DOT + NUMBER and `1.` as NUMBER + DOT
    # ("Expected attribute name") - both are valid Python float literals.
    env = _run(
        'a = .5\n'
        'b = 1.\n'
        'c = .5e2\n'
        'd = .5j\n'
        'e = 1. + .5\n'
    )
    assert env["a"] == 0.5
    assert env["b"] == 1.0
    assert env["c"] == 50.0
    assert env["d"] == 0.5j
    assert env["e"] == 1.5


def test_explicit_line_continuation():
    # Regression test: backslash-newline continuation raised
    # "Unexpected character '\\'".
    env = _run(
        'x = 1 + \\\n'
        '    2 + \\\n'
        '    3\n'
    )
    assert env["x"] == 6


def test_tab_indentation():
    # Regression test: tab indentation raised "Unexpected character '\t'".
    env = _run(
        'def f():\n'
        '\tif true:\n'
        '\t\treturn 42\n'
        'r = f()\n'
    )
    assert env["r"] == 42


def test_string_line_continuation_removed():
    """Regression test: a backslash-newline line continuation inside a
    non-raw string literal used to keep the newline (falling through to
    `return esc`), producing "line1\\nline2" instead of Python's
    "line1line2" - Python removes both the backslash and the newline.
    """
    env = _run('x = "line1\\\nline2"\n')
    assert env["x"] == "line1line2"


def test_triple_quoted_string_line_continuation_removed():
    env = _run('x = """a\\\nb"""\n')
    assert env["x"] == "ab"


def test_raw_string_backslash_newline_is_kept():
    env = _run('x = r"a\\\nb"\n')
    assert env["x"] == "a\\\nb"
