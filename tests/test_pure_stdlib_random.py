"""Tests for pure EL random module (random.el). Uses a splitmix64-style
PRNG, not Python's Mersenne Twister, so sequences are not oracle-
comparable to Python's real random module - these check ranges, types,
seed-reproducibility, and statistical sanity instead, mirroring what
tests/test_stdlib_random.py already checks for the FFI version."""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_randint_range_many_trials(monkeypatch):
    env = run("""
import random
ok = true
i = 0
while i < 500:
    x = random.randint(1, 10)
    if x < 1 or x > 10:
        ok = false
    i = i + 1
r = ok
""", monkeypatch)
    assert env["r"] is True


def test_random_float_range(monkeypatch):
    env = run("""
import random
ok = true
i = 0
while i < 500:
    f = random.random()
    if f < 0.0 or f >= 1.0:
        ok = false
    i = i + 1
r = ok
""", monkeypatch)
    assert env["r"] is True


def test_choice_returns_element_of_sequence(monkeypatch):
    env = run("import random\nr = random.choice([10, 20, 30])\n", monkeypatch)
    assert env["r"] in [10, 20, 30]


def test_randrange_with_step(monkeypatch):
    env = run("""
import random
ok = true
i = 0
while i < 200:
    x = random.randrange(0, 100, 10)
    if x % 10 != 0 or x < 0 or x >= 100:
        ok = false
    i = i + 1
r = ok
""", monkeypatch)
    assert env["r"] is True


def test_uniform_range(monkeypatch):
    env = run("import random\nr = random.uniform(1.0, 2.0)\n", monkeypatch)
    assert 1.0 <= env["r"] <= 2.0


def test_seed_reproducible(monkeypatch):
    env = run("""
import random
random.seed(42)
a = random.randint(1, 1000)
random.seed(42)
b = random.randint(1, 1000)
r = a == b
""", monkeypatch)
    assert env["r"] is True


def test_seed_with_string(monkeypatch):
    env = run("""
import random
random.seed("hello")
a = random.random()
random.seed("hello")
b = random.random()
r = a == b
""", monkeypatch)
    assert env["r"] is True


def test_sample_count_and_membership(monkeypatch):
    env = run("""
import random
lst = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
s = random.sample(lst, 3)
r = [len(s), len(set(s)), all([x in lst for x in s])]
""", monkeypatch)
    assert env["r"] == [3, 3, True]


def test_sample_with_counts_favors_heavy_weight(monkeypatch):
    # counts expands "a" to 10 repeats of the same original element
    # before drawing, so (unlike a plain sample()) the result can
    # legitimately contain "a" more than once - it's sampling from the
    # expanded multiset without replacement, not deduping by value.
    env = run("""
import random
lst = ["a", "b", "c"]
s = random.sample(lst, 3, counts=[10, 1, 1])
r = [len(s), s.count("a") >= 1]
""", monkeypatch)
    assert env["r"] == [3, True]


def test_shuffle_preserves_elements(monkeypatch):
    env = run("""
import random
lst = [1, 2, 3, 4, 5]
random.shuffle(lst)
r = sorted(lst)
""", monkeypatch)
    assert env["r"] == [1, 2, 3, 4, 5]


def test_gauss_returns_float(monkeypatch):
    env = run("import random\nr = type(random.gauss(0, 1))\n", monkeypatch)
    assert env["r"] == "float"


def test_choices_with_weights_favors_heavy_weight(monkeypatch):
    env = run("""
import random
random.seed(1)
picks = random.choices([1, 2, 3], weights=[1, 1, 1000], k=200)
r = picks.count(3) > 150
""", monkeypatch)
    assert env["r"] is True


def test_choices_with_cum_weights_favors_heavy_weight(monkeypatch):
    """Pre-computed cumulative weights (mutually exclusive with
    weights) must behave like the equivalent weights= call, not raise
    "Unexpected keyword args: cum_weights"."""
    env = run("""
import random
random.seed(1)
picks = random.choices([1, 2, 3], cum_weights=[1, 2, 1002], k=200)
r = picks.count(3) > 150
""", monkeypatch)
    assert env["r"] is True


def test_getrandbits_range(monkeypatch):
    env = run("""
import random
random.seed(42)
vals = [random.getrandbits(8) for _ in range(50)]
zero = random.getrandbits(0)
""", monkeypatch)
    assert all(0 <= v < 256 for v in env["vals"])
    assert env["zero"] == 0


def test_randbytes(monkeypatch):
    env = run("""
import random
random.seed(1)
b = random.randbytes(8)
n = len(b)
""", monkeypatch)
    assert env["n"] == 8
    assert isinstance(env["b"], bytes)


def test_distribution_variates_ranges(monkeypatch):
    env = run("""
import random
random.seed(7)
g = random.gammavariate(2, 1)
b = random.betavariate(2, 2)
p = random.paretovariate(2)
w = random.weibullvariate(1, 2)
ln = random.lognormvariate(0, 1)
""", monkeypatch)
    assert env["g"] > 0
    assert 0 <= env["b"] <= 1
    assert env["p"] >= 1
    assert env["w"] >= 0
    assert env["ln"] > 0


def test_randrange_negative_step(monkeypatch):
    env = run("""
import random
random.seed(3)
allowed = [10, 8, 6, 4, 2]
ok = true
i = 0
while i < 100:
    x = random.randrange(10, 0, -2)
    if not (x in allowed):
        ok = false
    i = i + 1
r = random.Random(11)
ok2 = true
i = 0
while i < 100:
    y = r.randrange(10, 0, -2)
    if not (y in allowed):
        ok2 = false
    i = i + 1
res = ok and ok2
""", monkeypatch)
    assert env["res"] is True


def test_randrange_zero_step_raises_value_error(monkeypatch):
    env = run("""
import random
caught = false
try:
    x = random.randrange(1, 10, 0)
except ValueError:
    caught = true
r = random.Random(1)
caught2 = false
try:
    y = r.randrange(1, 10, 0)
except ValueError:
    caught2 = true
res = caught and caught2
""", monkeypatch)
    assert env["res"] is True


def test_randint_empty_range_raises_value_error(monkeypatch):
    env = run("""
import random
caught = false
try:
    x = random.randint(5, 1)
except ValueError:
    caught = true
r = random.Random(1)
caught2 = false
try:
    y = r.randint(5, 1)
except ValueError:
    caught2 = true
res = caught and caught2
""", monkeypatch)
    assert env["res"] is True


def test_choice_empty_sequence_raises_index_error(monkeypatch):
    env = run("""
import random
caught = false
try:
    x = random.choice([])
except IndexError:
    caught = true
r = random.Random(1)
caught2 = false
try:
    y = r.choice([])
except IndexError:
    caught2 = true
res = caught and caught2
""", monkeypatch)
    assert env["res"] is True


def test_sample_size_out_of_bounds_raises_value_error(monkeypatch):
    env = run("""
import random
caught = 0
try:
    a = random.sample([1, 2, 3], 5)
except ValueError:
    caught = caught + 1
try:
    b = random.sample([1, 2, 3], -1)
except ValueError:
    caught = caught + 1
r = random.Random(1)
try:
    c = r.sample([1, 2, 3], 5)
except ValueError:
    caught = caught + 1
try:
    d = r.sample([1, 2, 3], -1)
except ValueError:
    caught = caught + 1
res = caught
""", monkeypatch)
    assert env["res"] == 4
