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
