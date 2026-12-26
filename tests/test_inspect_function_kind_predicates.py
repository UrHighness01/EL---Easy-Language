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


def test_inspect_function_kind_predicates(tmp_path):
    out = _run_el(
        """
import inspect

def g():
    pass

async def ag():
    pass

def genf():
    yield 1

async def agenf():
    yield 1

print(inspect.iscoroutinefunction(g))
print(inspect.iscoroutinefunction(ag))
print(inspect.isgeneratorfunction(genf))
print(inspect.isgeneratorfunction(g))
print(inspect.isasyncgenfunction(agenf))
print(inspect.isasyncgenfunction(ag))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["False", "True", "True", "False", "True", "False"]


def test_inspect_ismodule_isgenerator_isbuiltin_and_doc_fns(tmp_path):
    """inspect.ismodule/isgenerator/isawaitable/isbuiltin/getdoc/cleandoc
    were missing from the EL inspect module ("Attribute ... not found"),
    and isgenerator returned False for EL's own Generator/GenExprGenerator
    objects."""
    out = _run_el(
        """
import inspect
def gen():
    yield 1
g = gen()
ge = (x for x in [1])
print(inspect.ismodule(inspect))
print(inspect.ismodule(5))
print(inspect.isgenerator(g))
print(inspect.isgenerator(ge))
print(inspect.isgenerator([1]))
print(inspect.isbuiltin(len))
print(inspect.isawaitable(5))
print(inspect.cleandoc("  a\\n    b\\n"))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == [
        "True", "False", "True", "True", "False", "True", "False", "a", "b",
    ]
