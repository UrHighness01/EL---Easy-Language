"""
Regression test: a raw string ending in an even run of backslashes before
the closing quote, e.g. r"\\" (two literal backslashes), must lex correctly
instead of raising "Unterminated string".

CPython's raw-string rule: a backslash always pairs with the character
immediately after it as one literal unit (kept as-is, escape processing
skipped), and that paired character never terminates the string - even
when it's the quote. The lexer previously only applied this pairing when
the very next character was the quote or a newline; for any other next
character (including another backslash) it left that character for the
next loop iteration, which broke backslash-parity counting and made a
second backslash wrongly "protect" the closing quote that followed it.
"""
import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_raw_string_two_trailing_backslashes():
    interp = run(r'''
result = r"\\"
''')
    assert interp.env.get('result') == "\\\\"


def test_raw_string_four_trailing_backslashes():
    interp = run(r'''
result = r"\\\\"
''')
    assert interp.env.get('result') == "\\\\\\\\"


def test_raw_string_text_then_two_trailing_backslashes():
    interp = run(r'''
result = r"a\\"
''')
    assert interp.env.get('result') == "a\\\\"


def test_raw_string_single_trailing_backslash_still_escapes_quote():
    interp = run(textwrap.dedent(r'''
    result = r"a\"b"
    '''))
    assert interp.env.get('result') == 'a\\"b'
