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


def test_profile_export_speedscope(tmp_path: Path):
    src = (
        "i = 0\n"
        "s = 0\n"
        "while i < 3:\n"
        "  s = s + i\n"
        "  i = i + 1\n"
        "return s\n"
    )
    chunk = _compile_src(src)
    out_file = tmp_path / "speedscope.json"
    vm = VM(
        profile=True,
        profile_json=True,
        profile_export='speedscope',
        profile_export_out=str(out_file),
    )
    res = vm.run(chunk)
    assert res == 3
    assert out_file.exists() and out_file.stat().st_size > 0
    data = json.loads(out_file.read_text(encoding='utf-8'))
    assert data.get("$schema", "").startswith("https://www.speedscope.app/")
    assert isinstance(data.get("shared", {}).get("frames"), list)
    assert isinstance(data.get("profiles"), list) and data["profiles"][0].get("type") == "sampled"
