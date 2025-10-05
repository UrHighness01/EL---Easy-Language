import json

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_json_filter_stack_size_and_op(tmp_path):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    ch = _compile_src(src)
    out_file = tmp_path / "trace.jsonl"
    vm = VM(trace=True, trace_json=True, trace_out=str(out_file), trace_json_filter="stack_size>=1 and op==ADD")
    vm.run(ch)
    lines = [json.loads(x) for x in out_file.read_text(encoding='utf-8').splitlines()]
    assert all((ln.get('stack_size', 0) >= 1 and ln.get('op') == 'ADD') for ln in lines)


essrc = (
    "def foo(x):\n"
    "  return x\n"
    "a = foo(1)\n"
)

def test_trace_json_filter_regex_fn(tmp_path):
    ch = _compile_src(essrc)
    out_file = tmp_path / "trace2.jsonl"
    vm = VM(trace=True, trace_json=True, trace_out=str(out_file), trace_json_filter="fn~/^foo$/")
    vm.run(ch)
    lines = [json.loads(x) for x in out_file.read_text(encoding='utf-8').splitlines()]
    # All records should be from fn == 'foo' when present; otherwise allowed records may be functionless top-level
    assert all((ln.get('fn') == 'foo') for ln in lines if 'fn' in ln)
