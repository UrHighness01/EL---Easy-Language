from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_profile_export_collapsed(tmp_path: Path):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    ch = _compile_src(src)
    out_file = tmp_path / "ops.collapsed"
    vm = VM(profile=True, profile_json=True, profile_export='collapsed', profile_export_out=str(out_file))
    vm.run(ch)
    data = out_file.read_text(encoding='utf-8').strip().splitlines()
    # Expect lines in the format "OPCODE count"
    assert any(line.startswith('CONST ') for line in data)
    assert all(' ' in line for line in data)
