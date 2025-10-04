from el.ir import FunctionValue
from el.disasm import disassemble_function
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk, Compiler


def _compile_fn(src: str) -> FunctionValue:
    toks = Lexer(src).lex()
    block = Parser(toks).parse()
    # assume module block contains a single function def assigned to global
    # We compile the body of the function using the nested compiler path
    # by extracting it through the parser conventions.
    # For simplicity, compile the module and then pull FunctionValue from constants.
    chunk = compile_to_chunk(block)
    fnvals = [c for c in chunk.constants if isinstance(c, FunctionValue)]
    assert fnvals, "no function value found in constants"
    return fnvals[0]


def test_disassemble_function_includes_metadata():
    src = (
        "def outer(a, *r, **k):\n"
        "    x = 1\n"
        "    def inner(b):\n"
        "        return a + x + b\n"
        "    return inner\n"
    )
    fn = _compile_fn(src)
    out = disassemble_function(fn)
    assert "; params=" in out
    assert "; upvalue_base=" in out
    assert "; upvalue_names=" in out
