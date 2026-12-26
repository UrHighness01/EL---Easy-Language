"""Regression test: Path.glob()/rglob() only matched a single path
segment against the whole pattern, so a multi-segment pattern like
"*/*.txt" or "**/*.txt" silently found nothing, despite real Python's
pathlib supporting both. Fixed by delegating to the glob module's own
full-pathname matching.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_glob_and_rglob_multisegment_patterns(tmp_path, capsys):
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.txt").write_text("")
    (tmp_path / "sub" / "b.txt").write_text("")

    base = str(tmp_path)
    code = f"""
from pathlib import Path
p = Path({base!r})
print(sorted([str(x) for x in p.glob("*/*.txt")]))
print(sorted([str(x) for x in p.glob("**/*.txt")]))
print(sorted([str(x) for x in p.rglob("*.txt")]))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        f"['{base}/sub/b.txt']",
        f"['{base}/a.txt', '{base}/sub/b.txt']",
        f"['{base}/a.txt', '{base}/sub/b.txt']",
    ]
