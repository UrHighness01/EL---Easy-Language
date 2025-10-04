import subprocess, sys, os, io

def test_docs_rules_md_is_in_sync(tmp_path):
    # Run the generator
    cmd = [sys.executable, '-m', 'el.scripts.generate_rules_md']
    env = os.environ.copy()
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=os.getcwd())
    assert proc.returncode == 0
    generated = proc.stdout.replace('\r\n', '\n')
    # Read committed docs/rules.md
    with io.open(os.path.join('docs', 'rules.md'), 'r', encoding='utf-8') as f:
        current = f.read().replace('\r\n', '\n')
    assert generated == current, "docs/rules.md is out of date; run: python -m el.scripts.generate_rules_md > docs/rules.md"
