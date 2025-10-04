from pathlib import Path
from tests.test_cli_fix import run_cli
import json


def test_explain_physical_mode_with_crlf(tmp_path: Path):
    # Config physical mode
    (tmp_path / 'el.toml').write_text('[lint]\ndisable_next_mode = "physical"\n', encoding='utf-8')
    content = (
        "# ellint: disable-next=L3026\r\n"
        "# comment\r\n"
        "if (a):\r\n"
        "    pass\r\n"
    )
    p = tmp_path / 'phys_crlf.el'
    p.write_bytes(content.encode('utf-8'))
    code, out, err = run_cli(['lint', '--format=json', '--explain-suppressions', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    data = json.loads(out)
    entry = data[next(iter(data))]
    eff = entry.get('disable_next_effective') or {}
    # In physical mode, effective maps to the immediate next physical line (which is a comment at line 2)
    assert '2' in eff and 'L3026' in eff['2']