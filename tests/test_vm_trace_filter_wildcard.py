from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_filter_op_wildcard_prefix(capsys):
    # Program that triggers LOAD and STORE opcodes
    src = (
        "x = 1\n"
        "y = x\n"
        "return y\n"
    )
    chunk = _compile_src(src)
    vm = VM(trace=True, trace_filter='op=LOAD*')
    vm.run(chunk)
    out = capsys.readouterr().out
    lines = [ln for ln in out.splitlines() if ln.strip().startswith('TRACE')]
    assert lines
    # Ensure only LOAD* ops appear
    assert all(' LOAD' in ln for ln in lines)
