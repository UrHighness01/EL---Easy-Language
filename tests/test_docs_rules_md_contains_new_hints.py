import sys, io, os

def test_rules_md_has_hints_for_new_rules(tmp_path):
    # Generate fresh rules markdown
    cmd = [sys.executable, '-m', 'el.scripts.generate_rules_md']
    import subprocess
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    txt = proc.stdout
    # Ensure the new rules codes appear in the table
    for code in ("L3033", "L3034", "L3035", "L3036"):
        assert f"| {code} |" in txt
    # Ensure that the Hints and examples section includes headings for new rules
    for code in ("L3033", "L3034", "L3035", "L3036"):
        assert f"### {code}" in txt
