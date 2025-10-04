from pathlib import Path
from tests.test_cli_fix import run_cli


def test_disable_next_physical_mode_respects_immediate_line(tmp_path: Path):
    # Set physical mode in el.toml
    (tmp_path / 'el.toml').write_text('[lint]\ndisable_next_mode = "physical"\n', encoding='utf-8')
    p = tmp_path / 'phys.el'
    p.write_text(
        "# ellint: disable-next=L3026\n# comment\n\nif (a):\n    pass\n",
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # Under physical, disable-next maps to the immediate next line (comment), so code is not protected
    assert 'if (a):' not in txt and 'if a:' in txt
