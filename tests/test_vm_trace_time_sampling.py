from el.vm import VM
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_time_sampling_first_only(capsys):
    # Large ms interval should emit exactly one trace record deterministically
    src = (
        "x = 1\n"
        "y = x + 2\n"
        "z = y * 3\n"
        "return z\n"
    )
    chunk = _compile_src(src)
    vm = VM(trace=True, trace_every_ms=1_000_000)  # 1000 seconds; effectively first-only
    vm.run(chunk)
    out = capsys.readouterr().out
    lines = [ln for ln in out.splitlines() if ln.strip().startswith('TRACE')]
    assert len(lines) == 1


def test_trace_time_sampling_zero_ms_many(capsys):
    # 0ms interval should not throttle output (acts like always-on time sampling)
    src = (
        "a = 0\n"
        "a = a + 1\n"
        "a = a + 2\n"
        "a = a + 3\n"
        "return a\n"
    )
    chunk = _compile_src(src)
    vm = VM(trace=True, trace_every_ms=0)
    vm.run(chunk)
    out = capsys.readouterr().out
    lines = [ln for ln in out.splitlines() if ln.strip().startswith('TRACE')]
    # Should be more than one trace line
    assert len(lines) > 1
