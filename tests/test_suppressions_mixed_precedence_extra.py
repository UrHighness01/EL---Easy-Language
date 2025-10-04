from pathlib import Path
from tests.test_cli_fix import run_cli


def test_inline_on_effective_target_line_wins_over_disable_next(tmp_path: Path):
    p = tmp_path / 'inline_over_next.el'
    p.write_text(
        (
            "# ellint: disable-next=L3026\n"
            "# comment\n"
            "\n"
            "if (a):  # ellint: disable=L3026\n"
            "    pass\n"
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # Inline disable on the effective target line ensures no change
    assert 'if (a):' in txt


def test_disable_next_all_protects_other_fixers_on_target_line(tmp_path: Path):
    p = tmp_path / 'next_all_blocks_other_rules.el'
    # Place disable-next=all directly before an indented pass so it targets the pass line
    p.write_text(
        (
            "if (a):\n"
            "    # ellint: disable-next=all\n"
            "    pass\n"
        ),
        encoding='utf-8',
    )
    # Run only the redundant-pass fixer
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3032', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # The 'pass' should remain due to disable-next=all protecting the target line
    assert '    pass' in txt
