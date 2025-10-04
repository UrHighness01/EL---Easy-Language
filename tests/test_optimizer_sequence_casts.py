from el.parser import Parser
from el.lexer import Lexer
from el.optimizer import optimize_block
from el.ast_nodes import Literal, ListLiteral, TupleLiteral, DictLiteral, Call, Var, Block, ExprStmt, Assign
import textwrap


def parse_and_optimize(src: str):
    clean = textwrap.dedent(src).lstrip('\n')
    toks = Lexer(clean).lex()
    prog = Parser(toks).parse()
    return optimize_block(prog)


def test_noop_list_tuple_dict_casts():
    src = """
    x = list([1, 2, 3])
    y = tuple((1, 2, 3))
    z = dict({"a": 1, "b": 2})
    """
    b = parse_and_optimize(src)
    assigns = [s for s in b.statements if isinstance(s, Assign)]
    assert isinstance(assigns[0].value, ListLiteral)
    assert isinstance(assigns[1].value, TupleLiteral)
    assert isinstance(assigns[2].value, DictLiteral)


def test_materialize_between_list_and_tuple():
    src = """
    a = list((1, 2, 3))
    b = tuple([1, 2, 3])
    """
    b = parse_and_optimize(src)
    assigns = [s for s in b.statements if isinstance(s, Assign)]
    assert isinstance(assigns[0].value, ListLiteral)
    assert isinstance(assigns[1].value, TupleLiteral)
