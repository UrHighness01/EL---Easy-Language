"""Tests for pure EL statistics module (statistics.el)."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_mean(monkeypatch):
    env = run("""
import statistics
m = statistics.mean([2, 4, 6, 8, 10])
""", monkeypatch)
    assert env["m"] == 6.0


def test_mean_of_ints_dividing_evenly_returns_int(monkeypatch):
    # Regression test: real Python's statistics.mean() computes the sum
    # exactly (via Fraction) and only converts to float at the end, so
    # an all-int input whose sum divides the count evenly comes back as
    # a plain int (type(mean([1,2,2,3,4,7,9])) is int, not float) -
    # plain `/` division always produced a float instead.
    env = run("""
import statistics
m1 = statistics.mean([1, 2, 2, 3, 4, 7, 9])
m2 = statistics.mean([1, 2, 3])
t1 = type(m1)
t2 = type(m2)
m_uneven = statistics.mean([1, 2])
t_uneven = type(m_uneven)
m_float_input = statistics.mean([1.0, 2.0, 3.0])
t_float_input = type(m_float_input)
""", monkeypatch)
    assert env["m1"] == 4 and env["t1"] == "int"
    assert env["m2"] == 2 and env["t2"] == "int"
    assert env["m_uneven"] == 1.5 and env["t_uneven"] == "float"
    assert env["m_float_input"] == 2.0 and env["t_float_input"] == "float"


def test_median_odd(monkeypatch):
    env = run("""
import statistics
m = statistics.median([1, 3, 5, 7, 9])
""", monkeypatch)
    assert env["m"] == 5


def test_median_even(monkeypatch):
    env = run("""
import statistics
m = statistics.median([1, 2, 3, 4])
""", monkeypatch)
    assert env["m"] == 2.5


def test_mode(monkeypatch):
    env = run("""
import statistics
m = statistics.mode([1, 2, 2, 3, 2, 4])
""", monkeypatch)
    assert env["m"] == 2


def test_variance_population(monkeypatch):
    env = run("""
import statistics
v = statistics.variance([2, 4, 4, 4, 5, 5, 7, 9], false)
""", monkeypatch)
    assert abs(env["v"] - 4.0) < 0.01


def test_stdev(monkeypatch):
    env = run("""
import statistics
s = statistics.stdev([2, 4, 4, 4, 5, 5, 7, 9], false)
""", monkeypatch)
    assert abs(env["s"] - 2.0) < 0.01


def test_min_max(monkeypatch):
    env = run("""
import statistics
mn = statistics.min_value([5, 3, 8, 1, 2])
mx = statistics.max_value([5, 3, 8, 1, 2])
""", monkeypatch)
    assert env["mn"] == 1
    assert env["mx"] == 8


def test_sum_product(monkeypatch):
    env = run("""
import statistics
s = statistics.sum_values([1, 2, 3, 4, 5])
p = statistics.product_values([1, 2, 3, 4, 5])
""", monkeypatch)
    assert env["s"] == 15
    assert env["p"] == 120


def test_range_value(monkeypatch):
    env = run("""
import statistics
r = statistics.range_value([3, 1, 7, 2, 9])
""", monkeypatch)
    assert env["r"] == 8


def test_correlation(monkeypatch):
    env = run("""
import statistics
c = statistics.correlation([1, 2, 3, 4, 5], [2, 4, 6, 8, 10])
""", monkeypatch)
    assert abs(env["c"] - 1.0) < 0.001


def test_pstdev_and_pvariance(monkeypatch):
    env = run("""
import statistics
s = statistics.pstdev([1, 2, 3, 4, 5])
v = statistics.pvariance([1, 2, 3, 4, 5])
""", monkeypatch)
    assert abs(env["s"] - 1.4142135623730951) < 1e-9
    assert env["v"] == 2


def test_median_low_and_high(monkeypatch):
    env = run("""
import statistics
lo = statistics.median_low([1, 2, 3, 4])
hi = statistics.median_high([1, 2, 3, 4])
""", monkeypatch)
    assert env["lo"] == 2
    assert env["hi"] == 3


def test_multimode(monkeypatch):
    env = run("""
import statistics
r = statistics.multimode([1, 1, 2, 2, 3])
""", monkeypatch)
    assert env["r"] == [1, 2]


def test_fmean(monkeypatch):
    env = run("""
import statistics
r = statistics.fmean([1, 2, 3, 4, 5])
""", monkeypatch)
    assert env["r"] == 3.0


def test_quantiles(monkeypatch):
    env = run("""
import statistics
q1 = statistics.quantiles([1, 2, 3, 4])
q2 = statistics.quantiles([1, 2, 3, 4, 5, 6], n=3)
""", monkeypatch)
    assert env["q1"] == [1.25, 2.5, 3.75]
    assert env["q2"] == [2.3333333333333335, 4.666666666666667]


def test_linear_regression_result_is_unpackable_collection(monkeypatch):
    """linear_regression() returned a plain dict, so the common Python
    idiom `slope, intercept = statistics.linear_regression(x, y)` bound
    the dict's keys ("slope", "intercept") instead of the numeric
    values, and repr() was a dict repr rather than Python's
    LinearRegression(slope=..., intercept=...). Now returns a
    LinearRegression object supporting attribute access, both
    subscript forms, and unpacking."""
    env = run("""
import statistics
lr = statistics.linear_regression([1, 2, 3], [2, 4, 6])
slope, intercept = lr
attr_slope = lr.slope
attr_intercept = lr.intercept
sub0 = lr[0]
sub_key = lr["slope"]
r = repr(lr)
eq_tuple = (lr == (2.0, 0.0))
mismatch = (lr == (1.0, 0.0))
""", monkeypatch)
    assert env["slope"] == 2.0
    assert env["intercept"] == 0.0
    assert env["attr_slope"] == 2.0
    assert env["attr_intercept"] == 0.0
    assert env["sub0"] == 2.0
    assert env["sub_key"] == 2.0
    assert env["r"] == "LinearRegression(slope=2.0, intercept=0.0)"
    assert env["eq_tuple"] is True
    assert env["mismatch"] is False


def test_linear_regression_result_is_hashable(monkeypatch):
    """Real Python's statistics.LinearRegression is a NamedTuple: hashable,
    with hash matching the plain (slope, intercept) tuple. The EL class had
    a custom __eq__ but no __hash__, so it raised TypeError on hash() and
    could not be used as a dict key."""
    env = run("""
import statistics
lr = statistics.linear_regression([1, 2, 3], [2, 4, 6])
h = hash(lr)
h_tuple = hash((lr.slope, lr.intercept))
d = {}
d[lr] = "ok"
d_lookup = d[lr]
lr2 = statistics.linear_regression([1, 2, 3], [2, 4, 6])
same_hash = (hash(lr) == hash(lr2))
""", monkeypatch)
    assert env["h"] == env["h_tuple"]
    assert env["d_lookup"] == "ok"
    assert env["same_hash"] is True


def test_stdev_uses_math_sqrt_not_homegrown_newton_approximation(monkeypatch):
    """stdev()/pstdev() previously took sqrt via a hand-rolled
    Newton's-method helper (sqrt_newton, fixed 1e-6 convergence
    tolerance) instead of math.sqrt(), losing precision in the last
    several decimal digits versus real Python's statistics.stdev()/
    pstdev() (which use math.sqrt()). In the default (FFI-backed)
    math module this now matches CPython to full double precision;
    under EL_PURE_STDLIB=1 (a pure-EL Newton-Raphson math.sqrt) it's
    still far closer than before, so a loose tolerance is used there."""
    import os
    import subprocess
    import sys

    code = """
import statistics
s1 = statistics.stdev([1, 2, 3, 4, 5])
s2 = statistics.pstdev([1, 2, 3, 4, 5])
print(s1)
print(s2)
"""
    script = "/tmp/_stdev_precision_probe.el"
    with open(script, "w") as f:
        f.write(code)
    env = dict(os.environ)
    env.pop("EL_PURE_STDLIB", None)
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", script],
        capture_output=True, text=True, env=env,
        cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    lines = result.stdout.strip().splitlines()
    assert lines[0] == "1.5811388300841898"
    assert lines[1] == "1.4142135623730951"


def test_fmean_always_returns_float_even_for_exact_int_result(tmp_path, monkeypatch):
    """Unlike mean() (which keeps an exact int for all-int data whose
    sum divides evenly, e.g. mean([1,2,3]) == 2, not 2.0 - matching
    real Python's statistics.mean()), fmean() always returns a float,
    even when the result is numerically a whole number."""
    code = """
import statistics
print(statistics.fmean([1, 2, 3]))
print(statistics.fmean([2, 4, 6, 8]))
print(isinstance(statistics.fmean([1, 2, 3]), float))
"""
    script = tmp_path / "probe.el"
    script.write_text(code)
    for pure in (None, "1"):
        if pure is None:
            monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
        else:
            monkeypatch.setenv("EL_PURE_STDLIB", pure)
        import os
        import subprocess
        import sys
        result = subprocess.run(
            [sys.executable, "-m", "el.cli", "run", str(script)],
            capture_output=True, text=True,
            cwd=os.path.dirname(os.path.dirname(__file__)), env=dict(os.environ),
        )
        assert result.returncode == 0, result.stderr
        lines = result.stdout.strip().splitlines()
        assert lines[0] == "2.0"
        assert lines[1] == "5.0"
        assert lines[2] == "True"


def test_mode_of_empty_data_raises_statistics_error(tmp_path, monkeypatch):
    """Real Python's statistics.mode([]) raises StatisticsError ("no
    mode for empty data"), a ValueError subclass - not a silently
    returned sentinel, unlike mean()/median()'s null-for-empty
    convention elsewhere in this module."""
    code = """
import statistics
caught = null
try:
    statistics.mode([])
except ValueError as e:
    caught = str(e)
print(caught)
"""
    script = tmp_path / "probe.el"
    script.write_text(code)
    for pure in (None, "1"):
        if pure is None:
            monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
        else:
            monkeypatch.setenv("EL_PURE_STDLIB", pure)
        import os
        import subprocess
        import sys
        result = subprocess.run(
            [sys.executable, "-m", "el.cli", "run", str(script)],
            capture_output=True, text=True,
            cwd=os.path.dirname(os.path.dirname(__file__)), env=dict(os.environ),
        )
        assert result.returncode == 0, result.stderr
        assert result.stdout.strip() == "no mode for empty data"


def test_variance_single_point_raises_statistics_error(tmp_path, monkeypatch):
    """Real Python's statistics.variance([x]) raises StatisticsError
    ("variance requires at least two data points") - sample variance
    divides by (n - 1), which is 0 for a single point, so CPython
    treats this as genuinely undefined rather than returning a
    sentinel. stdev() delegates to variance() and must raise too."""
    code = """
import statistics
caught_variance = null
try:
    statistics.variance([1])
except ValueError as e:
    caught_variance = str(e)
caught_stdev = null
try:
    statistics.stdev([1])
except ValueError as e:
    caught_stdev = str(e)
print(caught_variance)
print(caught_stdev)
"""
    script = tmp_path / "probe.el"
    script.write_text(code)
    for pure in (None, "1"):
        if pure is None:
            monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
        else:
            monkeypatch.setenv("EL_PURE_STDLIB", pure)
        import os
        import subprocess
        import sys
        result = subprocess.run(
            [sys.executable, "-m", "el.cli", "run", str(script)],
            capture_output=True, text=True,
            cwd=os.path.dirname(os.path.dirname(__file__)), env=dict(os.environ),
        )
        assert result.returncode == 0, result.stderr
        lines = result.stdout.strip().splitlines()
        assert lines == [
            "variance requires at least two data points",
            "variance requires at least two data points",
        ]
