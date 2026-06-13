from __future__ import annotations
import json, sys, subprocess, pytest
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    p = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return p.returncode, p.stdout, p.stderr


def _collect_pause_events(stderr: str):
    out = []
    for ln in stderr.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if obj.get('event') == 'pause':
            out.append(obj)
    return out


def _prog_text():
    # 1: def foo():
    # 2:     x = 1
    # 3: y = 0
    # 4: foo()
    # 5: y = y + 1
    return "\n".join([
        "def foo():",
        "    x = 1",
        "y = 0",
        "foo()",
        "y = y + 1",
        "",
    ])


def test_interp_next_does_not_step_into(tmp_path: Path):
    src = tmp_path / 's.el'
    src.write_text(_prog_text(), encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'interp',
        '--debug', '--debug-json', '--debug-json-verbose',
        '--break', ':4',
        '--debug-commands', 'bc; n; c',
    ], cwd=tmp_path)
    assert rc == 0
    evs = _collect_pause_events(err)
    assert len(evs) >= 2
    bp, nxt = evs[0], evs[1]
    assert bp.get('reason') == 'breakpoint'
    assert bp.get('line') == 4
    assert nxt.get('reason') in ('next', 'breakpoint')
    # Ensure we didn't step into foo: no frame named 'foo' should be present
    frames = nxt.get('frames') or []
    funcs = [str(fr.get('function') or '') for fr in frames]
    assert all((f != 'foo') for f in funcs)


def test_vm_next_does_not_step_into(tmp_path: Path):
    src = tmp_path / 's.el'
    src.write_text(_prog_text(), encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'vm',
        '--debug', '--debug-json', '--debug-json-verbose',
        '--break', ':4',
        '--debug-commands', 'bc; n; c',
    ], cwd=tmp_path)
    assert rc == 0
    evs = _collect_pause_events(err)
    assert len(evs) >= 2
    bp, nxt = evs[0], evs[1]
    assert bp.get('reason') == 'breakpoint'
    assert bp.get('line') == 4
    assert nxt.get('reason') in ('next', 'breakpoint')
    frames = nxt.get('frames') or []
    funcs = [str(fr.get('function') or '') for fr in frames]
    assert all((f != 'foo') for f in funcs)


def test_interp_step_steps_into_function(tmp_path: Path):
    src = tmp_path / 's.el'
    src.write_text(_prog_text(), encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'interp',
        '--debug', '--debug-json', '--debug-json-verbose',
        '--break', ':4',
        '--debug-commands', 'bc; s; c',
    ], cwd=tmp_path)
    assert rc == 0
    evs = _collect_pause_events(err)
    assert len(evs) >= 2
    bp, st = evs[0], evs[1]
    assert bp.get('reason') == 'breakpoint'
    assert bp.get('line') == 4
    assert st.get('reason') in ('step', 'breakpoint')
    # Expect to be inside foo: a frame named 'foo' should be present (usually top)
    frames = st.get('frames') or []
    funcs = [str(fr.get('function') or '').lower() for fr in frames]
    assert 'foo' in funcs


def test_vm_step_steps_into_function(tmp_path: Path):
    src = tmp_path / 's.el'
    src.write_text(_prog_text(), encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'vm',
        '--debug', '--debug-json', '--debug-json-verbose',
        '--break', ':4',
        '--debug-commands', 'bc; s; c',
    ], cwd=tmp_path)
    assert rc == 0
    evs = _collect_pause_events(err)
    assert len(evs) >= 2
    bp = evs[0]
    assert bp.get('reason') == 'breakpoint'
    assert bp.get('line') == 4
    # Within the next couple of pauses we should be inside foo
    found = False
    for st in evs[1:4]:
        if st.get('reason') not in ('step', 'breakpoint'):
            continue
        frames = st.get('frames') or []
        funcs = [str(fr.get('function') or '').lower() for fr in frames]
        top_fn = str(st.get('function') or '').lower()
        if ('foo' in funcs) or (top_fn == 'foo'):
            found = True
            break
    assert found, f"expected to step into foo, got: {[ (e.get('function'), e.get('line'), e.get('reason')) for e in evs[1:4] ]}"
