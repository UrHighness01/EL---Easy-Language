from pathlib import Path
from tests.test_cli_fix import run_cli

def test_disable_next_skips_intervening_comments_and_blanks(tmp_path: Path):
    p = tmp_path / 'skip.el'
    p.write_text(
        (
            """
# ellint: disable-next=L3026
# a comment

# another comment
if (a):
    pass
if (b):
    pass
            """
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # New semantics: disable-next applies to the next code-bearing line,
    # skipping intervening blank/comment-only lines. Therefore, the first
    # if-statement (a) remains unchanged, while the second (b) is fixed.
    assert 'if (a):' in txt and 'if a:' not in txt
    assert 'if (b):' not in txt and 'if b:' in txt
