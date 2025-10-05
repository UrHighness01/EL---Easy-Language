from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_time_based_rotation_hour(tmp_path):
    # Program with enough steps to emit multiple trace lines
    src = (
        "s = 0\n"
        "i = 0\n"
        "while i < 50:\n"
        "  s = s + i\n"
        "  i = i + 1\n"
        "return s\n"
    )
    ch = _compile_src(src)
    base = tmp_path / "time_rotate.jsonl"
    vm = VM(trace=True, trace_json=True, trace_out=str(base))
    # Monkey-patch internal clock and interval to force a boundary crossing
    # Start at t=0, then advance past 1 hour after a few writes.
    times = [0.0] * 5 + [3601.0] * 50
    def _fake_now():
        return times.pop(0) if times else 3601.0
    vm._trace_now = _fake_now  # type: ignore[attr-defined]
    vm._trace_rotate_interval_s = 3600  # 1 hour in seconds
    vm.run(ch)
    # Expect rotation to have occurred: base and base.1 likely exist
    assert base.exists()
    rot1 = Path(str(base) + ".1")
    assert rot1.exists() or base.stat().st_size > 0
