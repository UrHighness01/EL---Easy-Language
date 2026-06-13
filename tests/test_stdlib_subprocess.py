"""Tests for subprocess stdlib module."""
from __future__ import annotations
import sys
import pytest
from el.interpreter import Interpreter, RuntimeErrorEL
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ── run() basics ─────────────────────────────────────────────────────────────

def test_run_returncode_zero():
    env = run("""
import subprocess
result = subprocess.run(['true'])
rc = result.returncode
""")
    assert env["rc"] == 0


def test_run_returncode_nonzero():
    env = run("""
import subprocess
result = subprocess.run(['false'])
rc = result.returncode
""")
    assert env["rc"] != 0


def test_run_capture_stdout_text():
    env = run("""
import subprocess
result = subprocess.run(['echo', 'hello world'], capture_output=true, text=true)
out = result.stdout
""")
    assert env["out"] == "hello world\n"


def test_run_capture_stderr_text():
    env = run("""
import subprocess
result = subprocess.run(['sh', '-c', 'echo errline >&2'], capture_output=true, text=true)
err = result.stderr
""")
    assert env["err"] == "errline\n"


def test_run_no_capture_stdout_is_none():
    env = run("""
import subprocess
result = subprocess.run(['echo', 'hi'])
out = result.stdout
is_null = out == null
""")
    assert env["is_null"] is True


def test_run_stdout_as_string():
    env = run("""
import subprocess
result = subprocess.run(['echo', 'EL'], capture_output=true, text=true)
trimmed = result.stdout.strip()
""")
    assert env["trimmed"] == "EL"


def test_run_multiline_output():
    env = run("""
import subprocess
result = subprocess.run(['sh', '-c', 'printf "a\\nb\\nc\\n"'], capture_output=true, text=true)
lines = result.stdout.split(chr(10))
count = len(lines)
""")
    # 'a\nb\nc\n'.split('\n') = ['a','b','c','']  -> 4
    assert env["count"] == 4


def test_run_check_raises_on_nonzero():
    with pytest.raises(RuntimeErrorEL):
        run("""
import subprocess
subprocess.run(['false'], check=true)
""")


def test_run_check_ok_on_zero():
    env = run("""
import subprocess
result = subprocess.run(['true'], check=true)
rc = result.returncode
""")
    assert env["rc"] == 0


def test_run_shell_true():
    env = run("""
import subprocess
result = subprocess.run('echo shell_ok', capture_output=true, text=true, shell=true)
out = result.stdout.strip()
""")
    assert env["out"] == "shell_ok"


def test_run_args_attribute():
    env = run("""
import subprocess
result = subprocess.run(['echo', 'x'], capture_output=true, text=true)
first_arg = result.args[0]
""")
    assert env["first_arg"] == "echo"


def test_check_output():
    env = run("""
import subprocess
out = subprocess.check_output(['echo', 'check_out'], text=true)
trimmed = out.strip()
""")
    assert env["trimmed"] == "check_out"


def test_check_output_raises_on_error():
    with pytest.raises(RuntimeErrorEL):
        run("""
import subprocess
subprocess.check_output(['false'], text=true)
""")


def test_run_command_not_found():
    with pytest.raises(RuntimeErrorEL):
        run("""
import subprocess
subprocess.run(['__el_no_such_cmd__'])
""")
