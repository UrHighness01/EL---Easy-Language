import sys
from pathlib import Path
import subprocess


def run_cli(args, input_text=None, cwd=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE if input_text is not None else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    out, err = proc.communicate(input=input_text.encode('utf-8') if input_text is not None else None, timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')


def test_fix_rules_unknown_warns(tmp_path: Path):
    p = tmp_path / 'w.el'
    p.write_text('x = 1\n', encoding='utf-8')
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=NOPE,@unknown', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    # Should warn about unknown entries on stderr (but still run)
    assert "unknown fix rule 'NOPE'" in err
    assert "unknown fix macro '@unknown'" in err


def test_list_fix_macros():
    code, out, err = run_cli(['lint', '--list-fix-macros'])
    assert code in (0, 1, 0)
    assert '@empty-branches' in out and '@redundant-parens' in out and '@style-basics' in out and '@all-parens-and-branches' in out and '@safe-default-fixes' in out


def test_list_fix_macros_json():
    code, out, err = run_cli(['lint', '--list-fix-macros', '--format=json'])
    assert code in (0, 1, 0)
    assert '"@empty-branches"' in out and '"@all-parens-and-branches"' in out


def test_explain_safe_default_macro():
    code, out, err = run_cli(['lint', '--explain-macro', '@safe-default-fixes'])
    assert code in (0, 1, 0)
    assert '@safe-default-fixes' in out and 'L2006' in out and 'L3037' in out


def test_explain_macro():
    code, out, err = run_cli(['lint', '--explain-macro', '@empty-branches'])
    assert code in (0, 1, 0)
    assert '@empty-branches' in out and 'L3033' in out and 'L3037' in out


def test_fix_with_aggregate_macro(tmp_path: Path):
    p = tmp_path / 'agg.el'
    p.write_text(
        """
if (x):
    do()
else:
    pass
""",
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=@all-parens-and-branches', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # Redundant parens in if-condition and empty else removed
    assert 'if x:' in txt and 'else:' not in txt


def test_fix_rules_space_separated(tmp_path: Path):
    p = tmp_path / 'spaces.el'
    p.write_text('if x == true:\n    return 1\nelse:\n    return 2\n', encoding='utf-8')
    code, out, err = run_cli(['lint', '--fix', '--fix-rules', 'L3020 L3021', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert '== true' not in txt and 'else:' not in txt


def test_fix_redundant_bool_and_unwrap_else(tmp_path: Path):
    p = tmp_path / 'fixme.el'
    p.write_text(
        """
        def f(x):
            if x == true:
                return 1
            else:
                y = 2
                return y
        
        def g(y):
            if y != false:
                return 3
            else:
                return 4
        """,
        encoding='utf-8'
    )
    # Run lint with --fix and ensure file changed
    code, out, err = run_cli(['lint', '--fix', str(p)], cwd=tmp_path)
    # Lint may still report issues; we only care that it runs
    assert code in (0, 1)
    new_src = p.read_text(encoding='utf-8')
    # Redundant bool compares removed and else unwrapped (two 'else:' should be gone)
    assert '== true' not in new_src and '!= false' not in new_src
    assert new_src.count('else:') == 0


def test_fix_stdin_stdout_passthrough():
    # When using '-' (stdin/stdout), --fix should transform the stream
    src = "if a == false:\n    return 1\nelse:\n    return 2\n"
    code, out, err = run_cli(['lint', '--fix', '-'], input_text=src)
    # Process exits with status based on lint; content should reflect fixes
    assert code in (0, 1)
    assert '== false' not in out
    assert 'else:' not in out


def test_fix_rules_selection(tmp_path: Path):
    p = tmp_path / 'sel.el'
    p.write_text(
        """
        if a == true:
            return 1
        else:
            return 2
        """,
        encoding='utf-8'
    )
    # Apply only L3020
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3020', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert '== true' not in txt
    # else should remain
    assert 'else:' in txt
    # Now apply only L3021
    p.write_text(
        """
        if a == true:
            return 1
        else:
            return 2
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules', 'L3021', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # Comparison remains
    assert '== true' in txt
    # else unwrapped
    assert 'else:' not in txt


def test_fix_useless_exprstmt(tmp_path: Path):
    p = tmp_path / 'lit.el'
    p.write_text(
        """
        42
        "hello"
        [1,2,3]
        {"a":1}
        (1,2)
        true
        null
        print("keep")
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3023', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'print("keep")' in txt
    # Literal lines removed
    assert '42' not in txt
    assert '"hello"' not in txt
    assert '[1,2,3]' not in txt
    assert '{"a":1}' not in txt
    assert '(1,2)' not in txt
    assert 'true' not in txt
    assert 'null' not in txt


def test_fix_useless_exprstmt_stdin():
    src = '"hello"\nprint("x")\n'
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3023', '-'], input_text=src)
    assert code in (0, 1)
    assert 'print("x")' in out and '"hello"' not in out


def test_fix_unused_imports_simple(tmp_path: Path):
    p = tmp_path / 'imp.el'
    p.write_text(
        """
        import sample_mod
        import sample_mod as sm
        import sample_mod.sub
        x = 1
        print(x)
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L2006', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # All imports are unused and should be removed
    assert 'import sample_mod' not in txt
    assert 'import sample_mod as sm' not in txt
    assert 'import sample_mod.sub' not in txt


def test_fix_diff_mode_file(tmp_path: Path):
    p = tmp_path / 'diff.el'
    p.write_text('if a == true:\n    return 1\nelse:\n    return 2\n', encoding='utf-8')
    code, out, err = run_cli(['lint', '--fix-diff', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    # Expect unified diff headers
    assert out.startswith('--- ') and '\n+++ ' in out
    # File should remain unchanged
    assert p.read_text(encoding='utf-8').startswith('if a == true:')


def test_fix_diff_mode_stdin():
    src = 'if a == false\n    :\n        return 1\nelse:\n    return 2\n'
    code, out, err = run_cli(['lint', '--fix-diff', '-'], input_text=src)
    assert code in (0, 1)
    assert out.startswith('--- <stdin>') and '+++ <stdin> (fixed)' in out


def test_fix_unused_imports_keeps_used(tmp_path: Path):
    p = tmp_path / 'imp_used.el'
    p.write_text(
        """
        import sample_mod as sm
        y = sm.VALUE
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L2006', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # Import should remain since sm is referenced
    assert 'import sample_mod as sm' in txt


def test_fix_dead_store_adjacent(tmp_path: Path):
    p = tmp_path / 'dead.el'
    p.write_text(
        """
        def f():
            x = 1
            # comment
            
            x = compute()
            return x
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3022', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'x = 1' not in txt


def test_fix_dead_store_not_adjacent_kept(tmp_path: Path):
    p = tmp_path / 'dead2.el'
    p.write_text(
        """
        def f():
            x = 1
            print(x)
            x = 2
            return x
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3022', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    # The first assignment should remain because it's read before overwrite
    assert 'x = 1' in txt


def test_fix_unused_from_import_single(tmp_path: Path):
    p = tmp_path / 'fromimp.el'
    p.write_text(
        """
        from sample_mod import VALUE
        a = 1
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L2006', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'from sample_mod import VALUE' not in txt


def test_fix_unused_from_import_keeps_used(tmp_path: Path):
    p = tmp_path / 'fromimp_used.el'
    p.write_text(
        """
        from sample_mod import VALUE as V
        b = V
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L2006', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'from sample_mod import VALUE as V' in txt


def test_fix_unused_from_import_multi_all_unused(tmp_path: Path):
    p = tmp_path / 'fromimp_multi.el'
    p.write_text(
        """
        from sample_mod import A, B as Bee, C
        x = 1
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L2006', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'from sample_mod import' not in txt


def test_fix_unused_from_import_multi_keeps_if_any_used(tmp_path: Path):
    p = tmp_path / 'fromimp_multi_used.el'
    p.write_text(
        """
        from sample_mod import A, B as Bee, C
        y = Bee
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L2006', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'from sample_mod import A, B as Bee, C' in txt


def test_fix_double_negation_simple(tmp_path: Path):
    p = tmp_path / 'neg.el'
    p.write_text(
        """
        if not not ready:
            return 1
        else:
            return 2
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3025', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'not not ready' not in txt
    assert 'if ready:' in txt


def test_fix_double_negation_paren_attr(tmp_path: Path):
    p = tmp_path / 'neg2.el'
    p.write_text(
        """
        if not not (obj.flag):
            return 1
        else:
            return 2
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3025', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'not not (obj.flag)' not in txt
    assert 'if (obj.flag):' in txt


def test_fix_return_bool_if_true_false(tmp_path: Path):
    p = tmp_path / 'retbool.el'
    p.write_text(
        """
        if cond:
            return true
        else:
            return false
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3024', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert txt.strip().startswith('return cond')


def test_fix_return_bool_if_false_true(tmp_path: Path):
    p = tmp_path / 'retbool2.el'
    p.write_text(
        """
        if cond:
            return false
        else:
            return true
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3024', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert txt.strip().startswith('return not cond')


def test_fix_redundant_parens_if_simple(tmp_path: Path):
    p = tmp_path / 'paren.el'
    p.write_text(
        """
        if   (ready)   :
            return 1
        else:
            return 2
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'if   (ready)   :' not in txt
    assert 'if ready:' in txt


def test_fix_redundant_parens_if_attr(tmp_path: Path):
    p = tmp_path / 'paren2.el'
    p.write_text(
        """
        if (obj.flag):
            return 1
        else:
            return 2
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'if (obj.flag):' not in txt
    assert 'if obj.flag:' in txt


def test_fix_redundant_parens_elif(tmp_path: Path):
    p = tmp_path / 'paren3.el'
    p.write_text(
        """
        if ready:
            pass
        elif (other):
            pass
        else:
            pass
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3026', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'elif (other):' not in txt
    assert 'elif other:' in txt


def test_fix_redundant_parens_while_simple(tmp_path: Path):
    p = tmp_path / 'parenw.el'
    p.write_text(
        """
        while   (running)   :
            break
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3027', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'while   (running)   :' not in txt
    assert 'while running:' in txt


def test_fix_redundant_parens_while_attr(tmp_path: Path):
    p = tmp_path / 'parenw2.el'
    p.write_text(
        """
        while (obj.active):
            break
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3027', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'while (obj.active):' not in txt
    assert 'while obj.active:' in txt


def test_fix_redundant_parens_return_simple(tmp_path: Path):
    p = tmp_path / 'parenr.el'
    p.write_text(
        """
        def f():
            return (value)
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3028', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'return (value)' not in txt
    assert 'return value' in txt


def test_fix_redundant_parens_return_attr(tmp_path: Path):
    p = tmp_path / 'parenr2.el'
    p.write_text(
        """
        def g():
            return (obj.attr)
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3028', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'return (obj.attr)' not in txt
    assert 'return obj.attr' in txt


def test_fix_redundant_parens_assign_simple(tmp_path: Path):
    p = tmp_path / 'parena.el'
    p.write_text(
        """
        x = (y)
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3029', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'x = (y)' not in txt
    assert 'x = y' in txt


def test_fix_redundant_parens_assign_attr(tmp_path: Path):
    p = tmp_path / 'parena2.el'
    p.write_text(
        """
        result = (obj.field)
        """,
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3029', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'result = (obj.field)' not in txt
    assert 'result = obj.field' in txt


def test_fix_redundant_parens_for_iter_simple(tmp_path: Path):
    p = tmp_path / 'parenf.el'
    p.write_text(
        (
            """
            for x in (items):
                print(x)
            """
        ),
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3030', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'for x in (items):' not in txt
    assert 'for x in items:' in txt


def test_fix_redundant_parens_for_iter_attr(tmp_path: Path):
    p = tmp_path / 'parenf2.el'
    p.write_text(
        (
            """
            for k in (obj.collection):
                print(k)
            """
        ),
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3030', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'for k in (obj.collection):' not in txt
    assert 'for k in obj.collection:' in txt


def test_fix_redundant_parens_with_simple(tmp_path: Path):
    p = tmp_path / 'parenwth.el'
    p.write_text(
        (
            """
            with (resource):
                pass
            """
        ),
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3031', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'with (resource):' not in txt
    assert 'with resource:' in txt


def test_fix_redundant_parens_with_as(tmp_path: Path):
    p = tmp_path / 'parenwth2.el'
    p.write_text(
        (
            """
            with (obj.manager) as m:
                pass
            """
        ),
        encoding='utf-8'
    )
    code, out, err = run_cli(['lint', '--fix', '--fix-rules=L3031', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    txt = p.read_text(encoding='utf-8')
    assert 'with (obj.manager) as m:' not in txt
    assert 'with obj.manager as m:' in txt