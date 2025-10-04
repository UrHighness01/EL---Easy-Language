from pathlib import Path
from tests.test_cli_fix import run_cli
from el.fixer import apply_fixes


def test_empty_branches_macro_cli(tmp_path: Path):
    p = tmp_path / 'macro.el'
    p.write_text(
        (
            """
            if cond:
                ok()
            else:
                pass

            try:
                do()
            except E:
                pass
            except F:
                handle()

            if a:
                do()
            elif b:
                pass
            else:
                do2()
            """
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=@empty-branches', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    new_src = p.read_text(encoding='utf-8')
    # The empty else after 'if cond' should be removed
    assert 'else:\n                pass' not in new_src
    # The non-empty else at the end should remain
    assert new_src.count('else:') == 1
    assert 'do2()' in new_src
    assert 'except E' not in new_src  # empty except dropped, non-empty remains
    assert 'elif b:' not in new_src  # empty elif dropped


def test_empty_branches_macro_apply_fixes():
    src = (
        "if x:\n    ok()\nelse:\n    pass\n\n"
        "try:\n    w()\nexcept E:\n    pass\nexcept F:\n    h()\n"
    )
    out, changed = apply_fixes(src, rules=['@empty-branches'])
    assert changed
    assert 'else:' not in out
    assert 'except E' not in out


def test_macros_respect_inline_suppression(tmp_path: Path):
    # Disable empty-else (L3033) inline; macro should not remove that else
    p = tmp_path / 'sup.el'
    p.write_text(
        (
            """
            if a:
                do()
            else:  # ellint: disable=L3033
                pass
            """
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=@empty-branches', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'else:' in txt and 'pass' in txt


def test_redundant_parens_macro_cli(tmp_path: Path):
    p = tmp_path / 'paren_macros.el'
    p.write_text(
        (
            """
            if   (ready)   :
                pass
            elif (other):
                pass
            while (running):
                break
            def f():
                return (value)
            x = (y)
            for k in (obj.items):
                pass
            with (mgr) as m:
                pass
            """
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=@redundant-parens', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    new_src = p.read_text(encoding='utf-8')
    assert '(ready)' not in new_src and 'elif (other):' not in new_src
    assert 'while (running):' not in new_src
    assert 'return (value)' not in new_src and 'x = (y)' not in new_src
    assert 'for k in (obj.items):' not in new_src
    assert 'with (mgr)' not in new_src


def test_style_basics_macro_apply_fixes():
    src = (
        'if x == true:\n    return 1\nelse:\n    return 2\n'  # L3020, L3021 not in style-basics by design
        '"hello"\n'  # L3023 useless exprstmt
        'if not not flag:\n    pass\n'  # L3025 double negation
        'def g():\n    pass\n    x = 1\n'  # L3032 redundant pass when followed by code at same indent
    )
    out, changed = apply_fixes(src, rules=['@style-basics'])
    assert changed
    assert '== true' not in out  # L3020 applied
    assert '"hello"' not in out  # L3023 removed
    assert 'not not flag' not in out  # L3025 simplified
    # Redundant pass in function body removed (function has more than just pass)
    assert 'def g():\n    pass\n    x = 1' not in out
    assert 'def g():\n    x = 1' in out


def test_file_disable_blocks_empty_branches_macro(tmp_path: Path):
    p = tmp_path / 'no_fix.el'
    p.write_text(
        (
            """
# ellint: file-disable=L3033
if cond:
    ok()
else:
    pass
"""
        ),
        encoding='utf-8',
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=@empty-branches', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # Empty else should remain due to file-level suppression of L3033
    assert 'else:' in txt and 'pass' in txt
