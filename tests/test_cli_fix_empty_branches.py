import sys
from pathlib import Path
from tests.test_cli_fix import run_cli


def test_fix_empty_else_except_finally_try_else_by_default(tmp_path: Path):
    p = tmp_path / 'empty_branches.el'
    p.write_text(
        (
            """
            if cond:
                x = 1
            else:
                pass

            try:
                do()
            except E:
                pass
            except F:
                handle()

            try:
                work()
            except G:
                handle()
            else:
                pass

            try:
                cleanup()
            except H:
                handle()
            finally:
                pass
            """
        ),
        encoding='utf-8',
    )

    code, out, err = run_cli(['lint', '--fix', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    new_src = p.read_text(encoding='utf-8')
    # else removed
    assert 'else:' not in new_src
    # empty except removed; non-empty handler remains
    assert 'except E' not in new_src
    assert 'except F' in new_src
    # try-else removed
    assert '\nelse:' not in new_src
    # finally removed when except present
    assert 'finally:' not in new_src


def test_keep_finally_without_except_by_default(tmp_path: Path):
    p = tmp_path / 'keep_finally.el'
    p.write_text(
        (
            """
            try:
                do_something()
            finally:
                pass
            """
        ),
        encoding='utf-8',
    )

    code, out, err = run_cli(['lint', '--fix', str(p)], cwd=tmp_path)
    assert code in (0, 1)
    new_src = p.read_text(encoding='utf-8')
    # The finally should be preserved because there is no except handler.
    assert 'finally:' in new_src
