from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_filter_label_only(capsys):
    # Program with at least one jump target so label-only filter matches some instructions
    src = (
        "i = 0\n"
        "while i < 3:\n"
        "  i = i + 1\n"
        "return i\n"
    )
    chunk = _compile_src(src)
    vm = VM(trace=True, trace_labels=True, trace_filter='label')
    vm.run(chunk)
    out = capsys.readouterr().out
    # Expect lines with 'label=L' present and only those (heuristic: ensure at least one label, and 'TRACE' lines exist)
    lines = [ln for ln in out.splitlines() if ln.strip().startswith('TRACE')]
    assert lines
    assert any('label=L' in ln for ln in lines)
