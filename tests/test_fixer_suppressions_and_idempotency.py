from pathlib import Path
from el.fixer import apply_fixes
from tests.test_cli_fix import run_cli


def test_inline_disable_blocks_parens_fix():
    src = "if (x):  # ellint: disable=L3026\n    pass\n"
    out, changed = apply_fixes(src, rules={"L3026"})
    assert out == src and not changed


def test_file_disable_blocks_parens_macro(tmp_path: Path):
    p = tmp_path / 'par.el'
    p.write_text(
        (
            """
# ellint: file-disable=L3026
if (x):
    pass
"""
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=@redundant-parens', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'if (x):' in txt


def test_idempotency_apply_fixes_twice():
    src = (
        'import x\n'  # likely unused import (L2006)
        'if a == true:\n    return 1\nelse:\n    return 2\n'  # L3020, L3021
        'if (y):\n    pass\n'  # L3026
        'if b:\n    ok()\nelse:\n    pass\n'  # L3033
    )
    once, changed1 = apply_fixes(src)
    twice, changed2 = apply_fixes(once)
    assert changed1
    assert twice == once
    assert not changed2
