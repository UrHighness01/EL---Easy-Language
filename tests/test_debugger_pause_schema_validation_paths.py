from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import os
import pytest


def _maybe_get_validator():
    try:
        import jsonschema  # type: ignore
        return jsonschema
    except Exception:
        pytest.skip("jsonschema not installed; skipping schema validation tests")


def _run_cli(args: list[str], cwd: Path | None = None, env: dict | None = None):
    env_vars = os.environ.copy()
    if env:
        env_vars.update(env)
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd, env=env_vars)
    return proc.returncode, proc.stdout, proc.stderr


def _first_pause(stderr_text: str):
    for line in stderr_text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get('event') == 'pause':
            return obj
    return None


@pytest.mark.parametrize("engine", ["interp", "vm"])
@pytest.mark.parametrize("mode", ["none", "flag_posix", "env_posix"])
def test_pause_event_schema_validates_with_paths_modes(engine: str, mode: str, tmp_path: Path):
    jsonschema = _maybe_get_validator()
    schema_path = Path(__file__).resolve().parents[2] / 'docs' / 'schemas' / 'debugger_pause_event.schema.json'
    schema = json.loads(schema_path.read_text(encoding='utf-8'))

    src = tmp_path / 'p.el'
    src.write_text("print(1)")

    args = ['run', '--debug', '--debug-json', '--break', ':1', '--debug-commands', 'bl; c', str(src)]
    env = None
    if engine == 'vm':
        args.insert(2, '--engine')
        args.insert(3, 'vm')
    if mode == 'flag_posix':
        # Prefer CLI flag
        args.insert(-1, '--debug-json-paths')
        args.insert(-1, 'posix')
    elif mode == 'env_posix':
        # Use env variable fallback
        env = {'EL_DEBUG_JSON_PATHS': 'posix'}

    rc, out, err = _run_cli(args, cwd=tmp_path, env=env)
    assert rc == 0
    obj = _first_pause(err)
    assert obj is not None, f"No pause event: {err}"
    # Validate against schema across modes
    jsonschema.validate(instance=obj, schema=schema)
