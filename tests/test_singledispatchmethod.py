import os
import subprocess
import sys


def _run_el(code, tmp_path):
    script = tmp_path / "probe.el"
    script.write_text(code)
    env = dict(os.environ)
    env["EL_PURE_STDLIB"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env, cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_singledispatchmethod_dispatches_by_annotated_type(tmp_path):
    out = _run_el(
        """
from functools import singledispatchmethod

class Handler:
    @singledispatchmethod
    def process(arg):
        return "default: " + str(arg)
    @process.register
    def _(arg: int):
        return "int: " + str(arg)
    @process.register
    def _(arg: str):
        return "str: " + arg

h = Handler()
print(h.process(5))
print(h.process("hi"))
print(h.process(3.14))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["int: 5", "str: hi", "default: 3.14"]
