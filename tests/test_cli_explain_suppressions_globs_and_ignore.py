import json
import os
from pathlib import Path
from tests.test_cli_fix import run_cli


def test_explain_suppressions_respects_ignore_and_globs(tmp_path: Path, monkeypatch):
    # Create a directory tree with two files
    d = tmp_path / 'src'
    d.mkdir()
    f1 = d / 'a.el'
    f2 = d / 'b.el'
    f1.write_text('# ellint: file-disable=L3026\n', encoding='utf-8')
    f2.write_text('# ellint: file-disable=L3032\n', encoding='utf-8')
    # Write .ellintignore to ignore b.el
    ig = tmp_path / '.ellintignore'
    ig.write_text('**/b.el\n', encoding='utf-8')
    # Run from tmp_path as CWD to pick up ignore file
    code, out, err = run_cli(['lint', '--format=json', '--explain-suppressions', 'src/**/*.el'], cwd=tmp_path)
    assert code in (0, 1)
    data = json.loads(out)
    # Only a.el should be included due to ignore
    keys = set(data.keys())
    assert any(str(f1) in k or k.endswith('src/a.el') for k in keys)
    assert not any(k.endswith('src/b.el') for k in keys)
    # And file-disable in a.el is present
    # Normalize by finding the a.el key
    akey = next(k for k in data.keys() if k.endswith('src/a.el'))
    assert data[akey]['file_disable'] == ['L3026']
