from pathlib import Path
from tests.test_cli_fix import run_cli
import json


def test_disable_next_effective_with_crlf_endings(tmp_path: Path):
    # Create a file with CRLF line endings to ensure mapping uses only LF for counting
    content = (
        "\r\n"
        "# ellint: disable-next=L3026\r\n"
        "# comment\r\n"
        "\r\n"
        "if (a):\r\n"
        "    pass\r\n"
    )
    p = tmp_path / 'crlf.el'
    p.write_bytes(content.encode('utf-8'))
    code, out, err = run_cli(['lint', '--format=json', '--explain-suppressions', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    data = json.loads(out)
    entry = data[next(iter(data))]
    eff = entry.get('disable_next_effective') or {}
    # Effective should still point to the code-bearing 'if' line.
    # With one blank at top and comments/blank after, the 'if' is logical line 5 in this CRLF text.
    assert '5' in eff and 'L3026' in eff['5']