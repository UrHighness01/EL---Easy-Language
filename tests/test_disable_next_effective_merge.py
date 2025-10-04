from pathlib import Path
from tests.test_cli_fix import run_cli
import json


def test_explain_effective_merges_multiple_directives(tmp_path: Path):
    p = tmp_path / 'merge.el'
    p.write_text(
        (
            """
# ellint: disable-next=L3026
# ellint: disable-next=L3030

for x in (y):
    pass
            """
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--format=json', '--explain-suppressions', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    data = json.loads(out)
    entry = data[next(iter(data))]
    eff = entry.get('disable_next_effective') or {}
    # Effective should target the 'for' line; with the leading blank it is line 5
    assert '5' in eff
    # Merged codes should include both L3026 and L3030 (order not guaranteed)
    merged = set(eff['5'])
    assert {'L3026', 'L3030'} <= merged


def test_cli_effective_mode_flag_overrides_config(tmp_path: Path):
    # Set physical mode in config but override to code via CLI flag
    (tmp_path / 'el.toml').write_text('[lint]\ndisable_next_mode = "physical"\n', encoding='utf-8')
    p = tmp_path / 'override.el'
    p.write_text(
        (
            """
# ellint: disable-next=L3026
# comment

if (a):
    pass
            """
        ),
        encoding='utf-8',
    )
    # In code mode, effective should target the 'if' line (line 5 in this content)
    code, out, err = run_cli(['lint', '--format=json', '--explain-suppressions', '--effective-mode=code', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    data = json.loads(out)
    entry = data[next(iter(data))]
    eff = entry.get('disable_next_effective') or {}
    assert '5' in eff and 'L3026' in eff['5']