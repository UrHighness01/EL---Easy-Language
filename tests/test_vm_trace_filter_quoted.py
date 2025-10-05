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


def test_trace_filter_file_with_space_prefix_quoted(capsys):
    src = (
        "a = 1\n"
        "b = 2\n"
        "return a + b\n"
    )
    chunk = _compile_src(src)
    # Attach a file-like name with a space in the folder
    setattr(chunk, 'name', 'Examples Folder/prog.el')
    # Use a quoted value so the space is preserved
    vm = VM(trace=True, trace_json=True, trace_filter='file="Examples Folder/*"')
    vm.run(chunk)
    out = capsys.readouterr().out
    recs = _read_jsonl(out)
    files = [r.get('file') for r in recs if isinstance(r.get('file'), str)]
    assert files and all(f.startswith('Examples Folder/') for f in files)
