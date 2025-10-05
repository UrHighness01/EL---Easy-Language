import json
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_json_filter_int_cast_ip(tmp_path):
    src = "return 1\n"
    ch = _compile_src(src)
    out_file = tmp_path / "trace.jsonl"
    vm = VM(trace=True, trace_json=True, trace_out=str(out_file), trace_json_filter="int(ip)>=0 and int(ip)<=1000")
    vm.run(ch)
    lines = [json.loads(x) for x in out_file.read_text(encoding='utf-8').splitlines()]
    assert all((isinstance(ln.get('ip'), int) and 0 <= int(ln['ip']) <= 1000) for ln in lines)


def test_trace_json_filter_between_on_ip(tmp_path):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    ch = _compile_src(src)
    out_file = tmp_path / "trace2.jsonl"
    vm = VM(trace=True, trace_json=True, trace_out=str(out_file), trace_json_filter="between(ip, 0, 1000)")
    vm.run(ch)
    lines = [json.loads(x) for x in out_file.read_text(encoding='utf-8').splitlines()]
    assert len(lines) > 0
    assert all(0 <= ln.get('ip', -1) <= 1000 for ln in lines)
