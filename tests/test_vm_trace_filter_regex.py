import json
from el.vm import VM
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def _read_jsonl(txt: str):
    return [json.loads(ln) for ln in txt.splitlines() if ln.strip()]


def test_trace_filter_op_regex_allow_and_deny(capsys):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    chunk = _compile_src(src)
    # allow ops matching /^LOAD.*/ and deny exact LOAD (case-insensitive via flag)
    vm = VM(trace=True, trace_json=True, trace_filter='op=/^LOAD.*/i op!=LOAD')
    vm.run(chunk)
    out = capsys.readouterr().out
    recs = _read_jsonl(out)
    ops = [r.get('op') for r in recs if isinstance(r.get('op'), str)]
    assert all(o.upper().startswith('LOAD') for o in ops)
    assert all(o.upper() != 'LOAD' for o in ops)


def test_trace_filter_fn_regex(capsys):
    src = (
        "def FooBar():\n"
        "  return 1\n"
        "x = FooBar()\n"
        "return x\n"
    )
    chunk = _compile_src(src)
    vm = VM(trace=True, trace_json=True, trace_filter='fn=/^Foo/ fn!=FooBar')
    vm.run(chunk)
    out = capsys.readouterr().out
    recs = _read_jsonl(out)
    fns = [r.get('fn') for r in recs if isinstance(r.get('fn'), str)]
    assert all(fn.startswith('Foo') for fn in fns)
    assert all(fn != 'FooBar' for fn in fns)


def test_trace_filter_file_regex(capsys):
    src = "return 0\n"
    chunk = _compile_src(src)
    setattr(chunk, 'name', 'examples/subdir/prog.el')
    vm = VM(trace=True, trace_json=True, trace_filter='file=/^examples\\/subdir\\/.*/')
    vm.run(chunk)
    out = capsys.readouterr().out
    recs = _read_jsonl(out)
    files = [r.get('file') for r in recs if isinstance(r.get('file'), str)]
    assert files and all(f.startswith('examples/subdir/') for f in files)
