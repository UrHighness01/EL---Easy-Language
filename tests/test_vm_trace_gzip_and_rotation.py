import json
import gzip
from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_trace_gzip_writes_gz_file(tmp_path):
    src = (
        "x = 0\n"
        "i = 0\n"
        "while i < 50:\n"
        "  x = x + i\n"
        "  i = i + 1\n"
        "return x\n"
    )
    chunk = _compile_src(src)
    out_file = tmp_path / "trace.jsonl.gz"
    vm = VM(trace=True, trace_json=True, trace_out=str(out_file), trace_gzip=True)
    res = vm.run(chunk)
    assert isinstance(res, int)
    # Ensure file exists and is a valid gzip stream with JSON lines
    assert out_file.exists() and out_file.stat().st_size > 0
    with gzip.open(out_file, 'rt', encoding='utf-8') as f:
        lines = [ln for ln in f.read().splitlines() if ln.strip()]
    assert len(lines) >= 5
    first = json.loads(lines[0])
    assert isinstance(first.get("op"), str)


def test_trace_rotation_size_based(tmp_path):
    # Generate enough output to trigger rotation with a very small threshold
    src = (
        "s = 0\n"
        "i = 0\n"
        "while i < 120:\n"
        "  s = s + i\n"
        "  i = i + 1\n"
        "return s\n"
    )
    chunk = _compile_src(src)
    base = tmp_path / "trace_rotate.jsonl"
    # Set max_bytes to a tiny size to force multiple rotations
    vm = VM(trace=True, trace_json=True, trace_out=str(base), trace_max_bytes=300, trace_rotate_keep=2)
    res = vm.run(chunk)
    assert isinstance(res, int)
    # After rotation keep=2, we expect base and base.1 to exist; base.2 may exist depending on writes
    assert base.exists()
    # At least one rotated file should exist
    rotated1 = Path(str(base) + ".1")
    rotated2 = Path(str(base) + ".2")
    assert rotated1.exists() or rotated2.exists()
    # Files should be non-empty
    assert base.stat().st_size > 0
    if rotated1.exists():
        assert rotated1.stat().st_size > 0
    if rotated2.exists():
        assert rotated2.stat().st_size > 0
