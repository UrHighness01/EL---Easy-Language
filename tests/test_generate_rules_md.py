import subprocess, sys, os


def test_generate_rules_md_runs_and_prints_header(tmp_path):
    # Run the module in a subprocess to avoid import state pollution
    cmd = [sys.executable, '-m', 'el.scripts.generate_rules_md']
    env = os.environ.copy()
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=os.getcwd())
    assert proc.returncode == 0
    out = proc.stdout
    assert out.startswith('# Lint Rules Reference')
    # Accept table with or without the Fixable column
    assert ('| Code | Default | Description |' in out) or ('| Code | Default | Fixable | Description |' in out)
