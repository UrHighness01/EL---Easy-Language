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


def test_initvar_forwarded_to_post_init_not_stored(tmp_path):
    out = _run_el(
        """
from dataclasses import dataclass, field, InitVar

@dataclass
class C:
    x: int
    y: InitVar[int] = 10
    total: int = field(init=false, default=0)
    def __post_init__(y):
        self.total = self.x + y

c = C(5, 20)
print(c.total)
print(c.x)
print(vars(c))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["25", "5", "{'x': 5, 'total': 25}"]


def test_initvar_excluded_from_fields_and_repr(tmp_path):
    out = _run_el(
        """
from dataclasses import dataclass, fields, InitVar

@dataclass
class C:
    x: int
    y: InitVar[int] = 10
    def __post_init__(y):
        pass

c = C(5, 20)
print(c)
print([f.name for f in fields(c)])
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["C(x=5)", "['x']"]
