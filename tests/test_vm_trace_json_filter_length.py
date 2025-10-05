import json
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_json_filter_len_on_fn(tmp_path):
    src = (
        "def foo(x):\n"
        "  return x\n"
        "a = foo(1)\n"
    )
    ch = _compile_src(src)
    out_file = tmp_path / "trace_len.jsonl"
    vm = VM(trace=True, trace_json=True, trace_out=str(out_file), trace_json_filter="len(fn)>=3")
    vm.run(ch)
    lines = [json.loads(x) for x in out_file.read_text(encoding='utf-8').splitlines()]
    # Any record with 'fn' should satisfy len(fn) >= 3
    assert all((len(ln.get('fn', '')) >= 3) for ln in lines if 'fn' in ln)
