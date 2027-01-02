"""Tests for random stdlib module."""
from __future__ import annotations
from el.interpreter import Interpreter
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


def _run_ffi_backed(code: str, monkeypatch):
    # tests/conftest.py defaults EL_PURE_STDLIB=1 for the whole session, so
    # the plain run() helper above actually exercises el/pure_stdlib's own
    # random module, not the FFI-backed el/stdlib/random.py these
    # regression tests target.
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    return run(code)


def test_randint_range():
    env = run("""
import random
x = random.randint(1, 10)
""")
    assert 1 <= env["x"] <= 10


def test_random_float():
    env = run("""
import random
f = random.random()
""")
    assert 0.0 <= env["f"] < 1.0


def test_choice():
    env = run("""
import random
c = random.choice([10, 20, 30])
""")
    assert env["c"] in [10, 20, 30]


def test_randrange():
    env = run("""
import random
x = random.randrange(0, 100, 10)
""")
    assert env["x"] in range(0, 100, 10)


def test_uniform():
    env = run("""
import random
f = random.uniform(1.0, 2.0)
""")
    assert 1.0 <= env["f"] <= 2.0


def test_seed_reproducible():
    env = run("""
import random
random.seed(42)
a = random.randint(1, 1000)
random.seed(42)
b = random.randint(1, 1000)
same = a == b
""")
    assert env["same"] is True


def test_sample():
    env = run("""
import random
lst = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
s = random.sample(lst, 3)
count = len(s)
""")
    assert env["count"] == 3
    assert all(x in range(1, 11) for x in env["s"])


def test_choice_preserves_elinstance_identity(monkeypatch):
    """Regression test: choice()/choices()/sample()'s generic FFI
    argument conversion flattened every ELInstance element in the
    input sequence into a plain dict of its fields before these
    functions ever ran, so the element returned was always a lossy
    dict copy instead of the real object.
    """
    env = _run_ffi_backed("""
import random

class Card:
    def __init__(name):
        self.name = name

random.seed(42)
cards = [Card("A"), Card("B"), Card("C")]
c = random.choice(cards)
cls_name = type(c).__name__
""", monkeypatch)
    assert env["cls_name"] == "Card"


def test_sample_preserves_elinstance_identity(monkeypatch):
    env = _run_ffi_backed("""
import random

class Card:
    def __init__(name):
        self.name = name

random.seed(42)
cards = [Card("A"), Card("B"), Card("C")]
samp = random.sample(cards, 2)
cls_names = [type(x).__name__ for x in samp]
""", monkeypatch)
    assert env["cls_names"] == ["Card", "Card"]


def test_ffi_random_getrandbits_randbytes_and_distributions(monkeypatch):
    """el/stdlib/random.py (FFI wrapper) lacked getrandbits, randbytes,
    paretovariate, weibullvariate, lognormvariate that the pure overlay
    has - calling them raised "Attribute ... not found"."""
    env = _run_ffi_backed("""
import random
random.seed(1)
bits = random.getrandbits(8)
raw = random.randbytes(4)
pv = random.paretovariate(2)
wv = random.weibullvariate(1, 2)
lnv = random.lognormvariate(0, 1)
""", monkeypatch)
    assert isinstance(env["bits"], int) and 0 <= env["bits"] < 256
    assert isinstance(env["raw"], bytes) and len(env["raw"]) == 4
    assert env["pv"] >= 1
    assert env["wv"] >= 0
    assert env["lnv"] > 0


def test_ffi_random_choices_cum_weights_matches_cpython(monkeypatch):
    """el/stdlib/random.py's choices() never accepted cum_weights at
    all, raising "choices() got an unexpected keyword argument
    'cum_weights'" - real Python's random.choices() accepts it as a
    pre-computed-cumulative alternative to weights. With the same seed
    and Mersenne Twister PRNG this is now bit-exact with real CPython."""
    env = _run_ffi_backed("""
import random
random.seed(1)
picks = random.choices(["a", "b", "c"], cum_weights=[1, 2, 3], k=5)
""", monkeypatch)
    import random as real_random
    real_random.seed(1)
    expected = real_random.choices(["a", "b", "c"], cum_weights=[1, 2, 3], k=5)
    assert env["picks"] == expected


def test_ffi_random_sample_counts_matches_cpython(monkeypatch):
    """el/stdlib/random.py's sample() never accepted counts at all,
    raising "sample() got an unexpected keyword argument 'counts'" -
    real Python's random.sample() accepts it as a per-element repeat
    count. With the same seed and Mersenne Twister PRNG this is now
    bit-exact with real CPython."""
    env = _run_ffi_backed("""
import random
random.seed(1)
picks = random.sample(["a", "b", "c"], counts=[3, 1, 1], k=3)
""", monkeypatch)
    import random as real_random
    real_random.seed(1)
    expected = real_random.sample(["a", "b", "c"], counts=[3, 1, 1], k=3)
    assert env["picks"] == expected
