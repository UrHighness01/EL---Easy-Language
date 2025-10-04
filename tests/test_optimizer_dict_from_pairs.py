from el.parser import Parser
from el.lexer import Lexer
from el.optimizer import optimize_block
from el.ast_nodes import DictLiteral, Assign
import textwrap


def parse_and_optimize(src: str):
    clean = textwrap.dedent(src).lstrip('\n')
    toks = Lexer(clean).lex()
    prog = Parser(toks).parse()
    return optimize_block(prog)


def test_dict_from_list_of_pairs():
    src = """
    d = dict([("a", 1), ("b", 2)])
    """
    b = parse_and_optimize(src)
    assigns = [s for s in b.statements if isinstance(s, Assign)]
    assert isinstance(assigns[0].value, DictLiteral)


def test_dict_from_tuple_of_pairs():
    src = """
    d = dict((("a", 1), ("b", 2)))
    """
    b = parse_and_optimize(src)
    assigns = [s for s in b.statements if isinstance(s, Assign)]
    assert isinstance(assigns[0].value, DictLiteral)
