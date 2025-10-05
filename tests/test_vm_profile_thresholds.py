from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_profile_min_count_threshold(tmp_path: Path, capsys):
    # Build a tiny program with a couple of ops so at least one falls below threshold
    src = (
        "a = 1\n"
        "b = 2\n"
        "return a\n"
    )
    ch = _compile_src(src)
    vm = VM(profile=True, profile_json=False, profile_min_count=100)  # absurdly high
    vm.run(ch)
    out = capsys.readouterr().out
    # With high threshold, no opcode lines should appear besides the header
    assert out.strip().splitlines()[0].startswith('; VM profile:')
    assert len([ln for ln in out.splitlines() if ln.strip().startswith(';  ')]) == 0
