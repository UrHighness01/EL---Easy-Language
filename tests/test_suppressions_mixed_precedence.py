from pathlib import Path
from tests.test_cli_fix import run_cli


def test_mixed_precedence_file_overrides_all_and_inline_scoped(tmp_path: Path):
    p = tmp_path / 'mix.el'
    p.write_text(
        (
            """
# ellint: file-disable=L3026
if (a):  # ellint: disable=L2006
    pass

# ellint: disable-next=L3026
if (b):
    pass
            """
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # File-level disable for L3026 should prevent any parens removal anywhere
    assert 'if (a):' in txt and 'if (b):' in txt