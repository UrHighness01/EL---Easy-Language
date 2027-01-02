"""
Regression test: csv_utils.el's parse() split the whole text into lines
*before* parsing fields, so a quoted field containing a literal newline
(valid per RFC 4180) was broken across two rows, corrupting the data -
the exact bug class already fixed in csv.el's reader() for this reason.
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


def test_quoted_field_with_embedded_newline_stays_in_one_row():
    interp = run(textwrap.dedent("""
    import csv_utils
    text = "a,\\"b\\nc\\",d\\ne,f,g"
    rows = csv_utils.parse(text)
    """))
    assert interp.env.get('rows') == [["a", "b\nc", "d"], ["e", "f", "g"]]


def test_blank_lines_outside_quotes_are_skipped():
    interp = run(textwrap.dedent("""
    import csv_utils
    text = "a,b\\n\\nc,d\\n"
    rows = csv_utils.parse(text)
    """))
    assert interp.env.get('rows') == [["a", "b"], ["c", "d"]]


def test_crlf_line_endings_handled():
    interp = run(textwrap.dedent("""
    import csv_utils
    text = "a,b\\r\\nc,d\\r\\n"
    rows = csv_utils.parse(text)
    """))
    assert interp.env.get('rows') == [["a", "b"], ["c", "d"]]
