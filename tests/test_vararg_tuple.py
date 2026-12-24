import subprocess
import sys
import textwrap


def run_el(code):
    import tempfile
    import os
    with tempfile.NamedTemporaryFile(suffix=".el", mode="w", delete=False) as f:
        f.write(textwrap.dedent(code))
        path = f.name
    try:
        env = dict(os.environ, EL_PURE_STDLIB="1")
        result = subprocess.run(
            [sys.executable, "-m", "el.cli", "run", path],
            capture_output=True, text=True, env=env,
        )
        return result.stdout, result.stderr
    finally:
        os.unlink(path)


def test_vararg_is_tuple():
    out, err = run_el("""
        def f(*args):
            return type(args)
        print(f(1, 2, 3))
    """)
    assert err == "", err
    assert out.strip() == "tuple"


def test_vararg_usable_as_dict_key():
    out, err = run_el("""
        cache = {}
        def memoize(f):
            def wrapper(*args):
                if args not in cache:
                    cache[args] = f(*args)
                return cache[args]
            return wrapper

        def fib(n):
            if n < 2:
                return n
            return fib(n - 1) + fib(n - 2)

        fib = memoize(fib)
        print(fib(20))
    """)
    assert err == "", err
    assert out.strip() == "6765"


def test_empty_vararg_is_empty_tuple():
    out, err = run_el("""
        def f(*args):
            return args
        print(f())
    """)
    assert err == "", err
    assert out.strip() == "()"
