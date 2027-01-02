"""
Regression test: `from ...pkg import name` (3+ leading dots) previously
raised a ParseError ("Expected 'import'"), because the lexer tokenizes a
run of exactly 3 dots as a single ELLIPSIS token (used elsewhere for the
`...` literal) rather than three separate DOT tokens, and
from_import_stmt's relative-level counting loop only matched DOT.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def test_triple_dot_relative_import_reaches_grandparent_package(tmp_path):
    pkg_dir = tmp_path / "pkg"
    sub1_dir = pkg_dir / "sub1"
    sub2_dir = sub1_dir / "sub2"
    sub2_dir.mkdir(parents=True)
    (pkg_dir / "__init__.el").write_text("")
    (sub1_dir / "__init__.el").write_text("")
    (sub2_dir / "__init__.el").write_text("")
    (pkg_dir / "top.el").write_text("TOPVAL = 42\n")
    (sub2_dir / "deep.el").write_text("from ...top import TOPVAL\nresult = TOPVAL\n")

    interp = Interpreter()
    interp.module_search_path = [str(tmp_path)]
    interp.load_module("pkg.sub1.sub2.deep")
    assert interp.module_cache["pkg.sub1.sub2.deep"]["result"] == 42


def test_four_dot_relative_import_also_tokenizes_correctly():
    # Even a run longer than exactly 3 (ELLIPSIS + one more DOT) must
    # still parse without a ParseError, though it will fail at runtime
    # (going above the top-level package) rather than at parse time.
    toks = Lexer("from ....pkg import x\n").lex()
    tree = Parser(toks).parse()
    assert tree is not None


def test_exactly_three_dots_parses_without_error():
    toks = Lexer("from ...pkg import x\n").lex()
    tree = Parser(toks).parse()
    assert tree is not None
