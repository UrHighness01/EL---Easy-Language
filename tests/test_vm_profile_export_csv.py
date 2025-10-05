from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_profile_export_csv_stdout(capsys):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    ch = _compile_src(src)
    vm = VM(profile=True, profile_export='csv')
    vm.run(ch)
    out_lines = capsys.readouterr().out.strip().splitlines()
    # Both the normal profile text and CSV may print to stdout; ensure CSV header is present
    assert any(line.strip() == 'op,count,pct' for line in out_lines)
    # And there should be at least one CSV data row
    assert any(line.startswith('CONST,') or line.startswith('LOAD') or line.startswith('STORE') for line in out_lines)


def test_profile_export_csv_file(tmp_path: Path):
    src = (
        "x = 1\n"
        "return x\n"
    )
    ch = _compile_src(src)
    target = tmp_path / 'profile.csv'
    vm = VM(profile=True, profile_export='csv', profile_export_out=str(target))
    vm.run(ch)
    text = target.read_text(encoding='utf-8')
    assert text.splitlines()[0] == 'op,count,pct'
