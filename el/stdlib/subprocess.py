"""
subprocess module - Run external commands and capture output.

Example:
    import subprocess

    result = subprocess.run(['echo', 'hello'], capture_output=true, text=true)
    print(result.stdout)      # 'hello\n'
    print(result.returncode)  # 0
"""

import subprocess as _subprocess


class CompletedProcess:
    """Result of subprocess.run()."""

    def __init__(self, returncode, stdout, stderr, args):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.args = args

    def __repr__(self):
        return (f"CompletedProcess(args={self.args!r}, returncode={self.returncode}, "
                f"stdout={self.stdout!r}, stderr={self.stderr!r})")


def run(args, capture_output=False, text=False, input=None, timeout=None,
        check=False, shell=False, cwd=None, env=None):
    """
    Run a command and return a CompletedProcess object.

    Args:
        args: Command as a list of strings, or a single string (with shell=True)
        capture_output: If true, capture stdout and stderr
        text: If true, decode stdout/stderr as strings
        input: Optional string/bytes to pass on stdin
        timeout: Optional timeout in seconds
        check: If true, raise RuntimeError on non-zero exit code
        shell: If true, run command through shell
        cwd: Working directory
        env: Environment dict

    Returns:
        CompletedProcess with .returncode, .stdout, .stderr, .args
    """
    # Convert EL lists to Python lists
    if isinstance(args, list):
        args = [str(a) for a in args]

    stdout_opt = _subprocess.PIPE if capture_output else None
    stderr_opt = _subprocess.PIPE if capture_output else None

    try:
        result = _subprocess.run(
            args,
            stdout=stdout_opt,
            stderr=stderr_opt,
            input=input,
            timeout=timeout,
            check=False,
            shell=bool(shell),
            cwd=cwd,
            env=env,
            text=bool(text),
        )
    except FileNotFoundError as e:
        raise RuntimeError(f"Command not found: {e}")
    except _subprocess.TimeoutExpired as e:
        raise RuntimeError(f"Command timed out: {e}")
    except OSError as e:
        raise RuntimeError(f"OS error running command: {e}")

    if check and result.returncode != 0:
        raise RuntimeError(
            f"Command returned non-zero exit code {result.returncode}: {args!r}"
        )

    return CompletedProcess(
        returncode=result.returncode,
        stdout=result.stdout,
        stderr=result.stderr,
        args=args,
    )


def check_output(args, text=False, timeout=None, shell=False, cwd=None):
    """
    Run command and return its stdout. Raise RuntimeError on non-zero exit.

    Returns stdout as string (text=True) or bytes (text=False).
    """
    if isinstance(args, list):
        args = [str(a) for a in args]
    try:
        return _subprocess.check_output(
            args,
            text=bool(text),
            timeout=timeout,
            shell=bool(shell),
            cwd=cwd,
            stderr=_subprocess.PIPE,
        )
    except _subprocess.CalledProcessError as e:
        raise RuntimeError(
            f"Command returned non-zero exit code {e.returncode}: {args!r}"
        )
    except FileNotFoundError as e:
        raise RuntimeError(f"Command not found: {e}")


def check_call(args, shell=False, cwd=None, timeout=None):
    """Run command, raise RuntimeError if it exits non-zero."""
    if isinstance(args, list):
        args = [str(a) for a in args]
    try:
        _subprocess.check_call(args, shell=bool(shell), cwd=cwd, timeout=timeout)
    except _subprocess.CalledProcessError as e:
        raise RuntimeError(
            f"Command returned non-zero exit code {e.returncode}: {args!r}"
        )
    except FileNotFoundError as e:
        raise RuntimeError(f"Command not found: {e}")


PIPE = _subprocess.PIPE
DEVNULL = _subprocess.DEVNULL
STDOUT = _subprocess.STDOUT

Popen = _subprocess.Popen


def call(args, shell=False, cwd=None, timeout=None):
    """Run command, return its exit code (no exception on non-zero)."""
    if isinstance(args, list):
        args = [str(a) for a in args]
    return _subprocess.call(args, shell=bool(shell), cwd=cwd, timeout=timeout)


def getoutput(cmd):
    """Run a shell command and return its combined stdout+stderr, stripped."""
    return _subprocess.getoutput(cmd)


def getstatusoutput(cmd):
    """Run a shell command, return (exit_code, combined_output_stripped)."""
    return _subprocess.getstatusoutput(cmd)
