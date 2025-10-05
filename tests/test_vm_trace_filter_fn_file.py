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


def test_trace_filter_fn_allow_and_deny(capsys):
    src = (
        "def Foo():\n"
        "  return 1\n"
        "def Bar():\n"
        "  return 2\n"
        "x = Foo()\n"
        "y = Bar()\n"
        "return x + y\n"
    )
    chunk = _compile_src(src)
    # Allow only functions starting with 'F', then deny exact FOO (case-insensitive)
    vm = VM(trace=True, trace_json=True, trace_filter='fn=F* fn!=FOO')
    vm.run(chunk)
    out = capsys.readouterr().out
    recs = _read_jsonl(out)
    # If any fn is present, ensure none equals 'Foo' and those present start with 'F'
    fns = [r.get('fn') for r in recs if isinstance(r.get('fn'), str)]
    assert all(fn[0].upper() == 'F' for fn in fns)
    assert all(fn.upper() != 'FOO' for fn in fns)


def test_trace_filter_file_allow_prefix(capsys, tmp_path):
    # Simulate a chunk with a name and ensure filtering by file prefix works
    src = (
        "a = 1\n"
        "b = 2\n"
        "return a + b\n"
    )
    chunk = _compile_src(src)
    # Attach a file-like name attribute
    setattr(chunk, 'name', 'examples/prog.el')
    vm = VM(trace=True, trace_json=True, trace_filter='file=examples/*')
    vm.run(chunk)
    out = capsys.readouterr().out
    recs = _read_jsonl(out)
    # All recs should include file and match the prefix
    files = [r.get('file') for r in recs if isinstance(r.get('file'), str)]
    assert files and all(f.startswith('examples/') for f in files)
