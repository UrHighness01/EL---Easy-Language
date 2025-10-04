from pathlib import Path
from tests.test_cli_fix import run_cli


def test_disable_next_all_blocks_multiple_fixers(tmp_path: Path):
    p = tmp_path / 'all.el'
    p.write_text(
        (
            """
# ellint: disable-next=all
if (a):
    return true
else:
    return false
            """
        ),
        encoding='utf-8',
    )
    # Apply a macro that includes both parens and return-bool simplifier
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=@all-parens-and-branches', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # With disable-next=all on the line before 'if', neither the redundant parens nor
    # the boolean-return simplification should occur on that target line.
    assert 'if (a):' in txt
    assert 'return a' not in txt and 'return not a' not in txt