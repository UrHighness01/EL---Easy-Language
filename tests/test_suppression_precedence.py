from pathlib import Path
from tests.test_cli_fix import run_cli


def test_file_disable_blocks_all_fixes_for_rule(tmp_path: Path):
    p = tmp_path / 'fd.el'
    p.write_text(
        (
            """
# ellint: file-disable=L3026
if (x):
    pass
if (y):
    pass
            """
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # Neither occurrence should be fixed
    assert 'if (x):' in txt and 'if (y):' in txt


def test_inline_disable_affects_only_that_line(tmp_path: Path):
    p = tmp_path / 'inline.el'
    p.write_text(
        (
            """if (a):  # ellint: disable=L3026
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
    # First if remains due to inline disable; second is fixed
    assert 'if (a):' in txt
    assert 'if (b):' not in txt and 'if b:' in txt


def test_disable_next_affects_only_immediate_next_line(tmp_path: Path):
    p = tmp_path / 'next2.el'
    p.write_text(
        (
            """
# ellint: disable-next=L3026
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
    # First if remains; second is fixed
    assert 'if (a):' in txt
    assert 'if (b):' not in txt and 'if b:' in txt


def test_unrelated_inline_disable_does_not_block_other_rules(tmp_path: Path):
    p = tmp_path / 'unrel.el'
    p.write_text(
        (
            """
if (c):  # ellint: disable=L3020
    pass
            """
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # L3020 suppression should not affect L3026; parentheses removed
    assert 'if (c):' not in txt and 'if c:' in txt


def test_file_disable_overrides_disable_next(tmp_path: Path):
    p = tmp_path / 'both.el'
    p.write_text(
        (
            """
# ellint: file-disable=L3026
# ellint: disable-next=L3026
if (z):
    pass
            """
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # File disable ensures no fixes for L3026 anywhere
    assert 'if (z):' in txt
