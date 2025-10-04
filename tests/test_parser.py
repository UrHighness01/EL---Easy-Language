from el.lexer import Lexer
from el.parser import Parser
from el.ast_nodes import Block, Assign, Binary, Literal, Var


def parse(src: str) -> Block:
    toks = Lexer(src).lex()
    return Parser(toks).parse()


def test_assign_add():
    ast = parse("x = 1 + 2\n")
    assert isinstance(ast, Block)
    stmt = ast.statements[0]
    assert isinstance(stmt, Assign)
    assert stmt.name == "x"
    assert isinstance(stmt.value, Binary)
    assert stmt.value.op == "+"
    assert isinstance(stmt.value.left, Literal) and stmt.value.left.value == 1
    assert isinstance(stmt.value.right, Literal) and stmt.value.right.value == 2
