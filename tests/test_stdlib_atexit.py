"""Regression test: EL had no `atexit` module at all (import atexit
raised "Module 'atexit' not found"). Added el/stdlib/atexit.py, which
wraps an EL callback so it can actually run through real atexit's exit
machinery - EL's Function/BuiltinFunction/... take an (interp, args)
calling convention, not a plain Python call, so a naive
atexit.register(func) passthrough would have registered something that
crashes (TypeError: missing 'interp'/'args') instead of ever calling the
EL callback, exactly the same problem el/stdlib/functools.py's
_el_call already solves for cmp_to_key/reduce/partial.

These run the EL script out-of-process (atexit callbacks only fire on
real interpreter shutdown) and check a file the callback writes.
"""
from __future__ import annotations

import os
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run_el_script(tmp_path, code, probe_name):
    probe_path = tmp_path / probe_name
    script_path = tmp_path / "script.el"
    script_path.write_text(code.replace("__PROBE__", str(probe_path)))
    env = dict(os.environ)
    env.pop("EL_PURE_STDLIB", None)
    subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script_path)],
        cwd=REPO_ROOT, env=env, capture_output=True, text=True, check=True,
    )
    return probe_path


def test_atexit_register_runs_el_callback_on_exit(tmp_path):
    probe = _run_el_script(tmp_path, """
import atexit
def on_exit():
    with open("__PROBE__", "w") as f:
        f.write("ran")
atexit.register(on_exit)
""", "probe.txt")
    assert probe.read_text() == "ran"


def test_atexit_register_forwards_args(tmp_path):
    probe = _run_el_script(tmp_path, """
import atexit
def on_exit(tag):
    with open("__PROBE__", "w") as f:
        f.write(tag)
atexit.register(on_exit, "tagged")
""", "probe.txt")
    assert probe.read_text() == "tagged"


def test_atexit_unregister_prevents_callback(tmp_path):
    probe = _run_el_script(tmp_path, """
import atexit
def on_exit():
    with open("__PROBE__", "w") as f:
        f.write("ran")
atexit.register(on_exit)
atexit.unregister(on_exit)
""", "probe.txt")
    assert not probe.exists()
