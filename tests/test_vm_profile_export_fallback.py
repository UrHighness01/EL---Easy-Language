import os
import json
from pathlib import Path
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_profile_export_fallback_stdout(tmp_path: Path, capsys):
    src = (
        "i = 0\n"
        "s = 0\n"
        "while i < 3:\n"
        "  s = s + i\n"
        "  i = i + 1\n"
        "return s\n"
    )
    chunk = _compile_src(src)
    # Point export_out to a path in a non-existent directory to trigger I/O error
    bad_dir = tmp_path / 'no' / 'such' / 'dir'
    out_path = bad_dir / 'speedscope.json'
    vm = VM(profile=True, profile_json=True, profile_export='speedscope', profile_export_out=str(out_path))
    res = vm.run(chunk)
    assert res == 3
    # Should have printed export JSON to stdout due to fallback
    captured = capsys.readouterr().out
    assert captured.strip().startswith('{') and 'speedscope.app' in captured


def test_profile_export_chrome_fallback_stdout(tmp_path: Path, capsys):
    src = (
        "x = 0\n"
        "while x < 2:\n"
        "  x = x + 1\n"
        "return x\n"
    )
    chunk = _compile_src(src)
    bad_dir = tmp_path / 'nowhere' / 'path'
    out_path = bad_dir / 'trace.json'
    vm = VM(profile=True, profile_json=True, profile_export='chrome', profile_export_out=str(out_path))
    res = vm.run(chunk)
    assert res == 2
    captured = capsys.readouterr().out
    assert captured.strip().startswith('{') and 'traceEvents' in captured
