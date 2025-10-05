from el.vm import VM
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_filter_op_negated_exact(capsys):
    src = (
        "x = 1\n"
        "y = x\n"
        "return y\n"
    )
    chunk = _compile_src(src)
    vm = VM(trace=True, trace_filter='op!=LOAD')
    vm.run(chunk)
    out = capsys.readouterr().out
    lines = [ln for ln in out.splitlines() if ln.strip().startswith('TRACE')]
    assert lines
    # Parse opcode from 'TRACE 0000: OPCODE ...'
    def _op(ln: str) -> str:
        try:
            after = ln.split(':', 1)[1].strip()
            return after.split()[0]
        except Exception:
            return ''
    ops = [_op(ln) for ln in lines]
    # No exact LOAD should appear; other LOAD_* may
    assert all(op != 'LOAD' for op in ops)


def test_trace_filter_op_negated_wildcard(capsys):
    src = (
        "x = 1\n"
        "y = x\n"
        "return y\n"
    )
    chunk = _compile_src(src)
    vm = VM(trace=True, trace_filter='op!=LOAD*')
    vm.run(chunk)
    out = capsys.readouterr().out
    lines = [ln for ln in out.splitlines() if ln.strip().startswith('TRACE')]
    assert lines
    def _op(ln: str) -> str:
        try:
            after = ln.split(':', 1)[1].strip()
            return after.split()[0]
        except Exception:
            return ''
    ops = [_op(ln) for ln in lines]
    # No LOAD* op should appear (LOAD, LOAD_GLOBAL, LOAD_UPVALUE)
    assert all(not op.startswith('LOAD') for op in ops)
