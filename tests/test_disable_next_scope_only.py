from pathlib import Path
from tests.test_cli_fix import run_cli


def test_disable_next_affects_only_next_line(tmp_path: Path):
    p = tmp_path / 'next.el'
    p.write_text(
        (
            """
# Two leading blanks to exercise offset

# ellint: disable-next=L3026
if (a):
    pass
if (b):
    pass
            """
        ),
        encoding='utf-8',
    )
    # Run a narrow fix for redundant parens in if
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # First if should remain parenthesized due to disable-next
    assert 'if (a):' in txt
    # Second if should be fixed
    assert 'if (b):' not in txt and 'if b:' in txt
