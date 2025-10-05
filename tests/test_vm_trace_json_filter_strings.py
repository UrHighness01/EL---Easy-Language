import json

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_json_filter_contains(tmp_path):
    src = (
        "def f():\n"
        "  return 1\n"
        "x = f()\n"
        "return x\n"
    )
    ch = _compile_src(src)
    out_file = tmp_path / 't.jsonl'
    vm = VM(trace=True, trace_json=True, trace_out=str(out_file), trace_json_filter='contains(fn, "f")')
    vm.run(ch)
    lines = [json.loads(x) for x in out_file.read_text(encoding='utf-8').splitlines()]
    assert all(('fn' in ln and 'f' in ln['fn']) for ln in lines)


def test_trace_json_filter_startswith_endswith(tmp_path):
    src = (
        "def alpha():\n"
        "  return 1\n"
        "y = alpha()\n"
        "return y\n"
    )
    ch = _compile_src(src)
    out_file = tmp_path / 't2.jsonl'
    vm = VM(trace=True, trace_json=True, trace_out=str(out_file), trace_json_filter='startswith(fn, "a") or endswith(fn, "a")')
    vm.run(ch)
    lines = [json.loads(x) for x in out_file.read_text(encoding='utf-8').splitlines()]
    assert all(('fn' in ln and (ln['fn'].startswith('a') or ln['fn'].endswith('a'))) for ln in lines if 'fn' in ln)
