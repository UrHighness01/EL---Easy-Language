from __future__ import annotations
"""
EL Random Standard Library Module

Provides random number generation and selection functions.
"""

# Import Python's random using importlib to avoid circular import
import random as _random_module
#REMOVED#('random')


# Integer random numbers
def randint(a: int, b: int) -> int:
    """Return a random integer N such that a <= N <= b."""
    return _random_module.randint(a, b)


def randrange(start: int, stop: int | None = None, step: int = 1) -> int:
    """
    Return a randomly selected element from range(start, stop, step).
    randrange(10) returns 0-9
    randrange(1, 10) returns 1-9
    randrange(0, 100, 10) returns 0, 10, 20, ..., 90
    """
    if stop is None:
        return _random_module.randrange(start)
    return _random_module.randrange(start, stop, step)


# Float random numbers
def random() -> float:
    """Return a random float in the range [0.0, 1.0)."""
    return _random_module.random()


def uniform(a: float, b: float) -> float:
    """Return a random float N such that a <= N <= b."""
    return _random_module.uniform(a, b)


def triangular(low: float = 0.0, high: float = 1.0, mode: float | None = None) -> float:
    """
    Return a random float with triangular distribution.
    low <= N <= high with most common value at mode.
    """
    if mode is None:
        return _random_module.triangular(low, high)
    return _random_module.triangular(low, high, mode)


# Sequence operations
#
# choice()/choices()/sample() are tagged _el_raw_args so a custom
# ELInstance element in `seq`/`population` keeps its real identity
# instead of being flattened to a plain dict of fields by the generic
# FFI argument conversion before these functions ever run - shuffle()
# never needed this (it mutates the list in place and returns nothing,
# so there's no return value to flatten), but choice()/sample() return
# elements straight out of the input, which otherwise always came back
# as a lossy dict copy rather than the real object.
def _as_sequence(interp, seq):
    """Real Python's random.choice/choices/sample call len()/indexing
    directly on `seq`, which crashes on an ELInstance implementing a
    custom __len__/__getitem__ (a user-defined sequence type) since it
    has no native Python len()/indexing of its own - converts such a
    value to a real Python list first (via EL's own iteration
    protocol), preserving each element's identity."""
    if type(seq).__name__ == 'ELInstance':
        return list(interp._to_iterable(seq))
    return seq


def choice(interp, seq: list | tuple | str):
    """Return a random element from the non-empty sequence seq."""
    return _random_module.choice(_as_sequence(interp, seq))


choice._el_raw_args = True


def choices(interp, population: list | tuple | str, weights: list | None = None,
            cum_weights: list | None = None, k: int = 1) -> list:
    """
    Return a k-length list of elements chosen from population with replacement.
    If weights is given, selections are made according to relative weights.
    cum_weights (mutually exclusive with weights) gives pre-computed
    cumulative weights directly, like real Python's random.choices().
    """
    population = _as_sequence(interp, population)
    return _random_module.choices(population, weights=weights, cum_weights=cum_weights, k=k)


choices._el_raw_args = True


def shuffle(seq: list) -> None:
    """Shuffle the sequence in place."""
    _random_module.shuffle(seq)


def sample(interp, population: list | tuple | str, k: int, counts: list | None = None) -> list:
    """
    Return a k-length list of unique elements from population.
    Used for random sampling without replacement. counts (optional)
    gives per-element repeat counts, like real Python's random.sample().
    """
    return _random_module.sample(_as_sequence(interp, population), k, counts=counts)


sample._el_raw_args = True


# Statistical distributions
def gauss(mu: float, sigma: float) -> float:
    """Gaussian (normal) distribution with mean mu and standard deviation sigma."""
    return _random_module.gauss(mu, sigma)


def normalvariate(mu: float, sigma: float) -> float:
    """Normal distribution (alias for gauss)."""
    return _random_module.normalvariate(mu, sigma)


def expovariate(lambd: float) -> float:
    """Exponential distribution with rate parameter lambd."""
    return _random_module.expovariate(lambd)


def betavariate(alpha: float, beta: float) -> float:
    """Beta distribution with shape parameters alpha and beta."""
    return _random_module.betavariate(alpha, beta)


def gammavariate(alpha: float, beta: float) -> float:
    """Gamma distribution with shape alpha and scale beta."""
    return _random_module.gammavariate(alpha, beta)


def paretovariate(alpha: float) -> float:
    """Pareto distribution with shape alpha."""
    return _random_module.paretovariate(alpha)


def weibullvariate(alpha: float, beta: float) -> float:
    """Weibull distribution with scale alpha and shape beta."""
    return _random_module.weibullvariate(alpha, beta)


def lognormvariate(mu: float, sigma: float) -> float:
    """Log-normal distribution with mean mu and standard deviation sigma."""
    return _random_module.lognormvariate(mu, sigma)


def getrandbits(k: int) -> int:
    """Return a non-negative int with k random bits."""
    return _random_module.getrandbits(k)


def randbytes(n: int) -> bytes:
    """Generate n random bytes."""
    return _random_module.randbytes(n)


# Seeding and state management
def seed(a: int | float | str | bytes | None = None) -> None:
    """
    Initialize the random number generator.
    If a is omitted or None, current system time is used.
    """
    _random_module.seed(a)


def getstate():
    """Return an object capturing the current internal state."""
    return _random_module.getstate()


def setstate(state) -> None:
    """Restore the internal state from a previous getstate() call."""
    _random_module.setstate(state)


# Random: real Python's own class, for an independent, seedable
# generator instance (e.g. `rng = random.Random(42)`) rather than the
# module-level shared one the functions above all use.
Random = _random_module.Random


# Module exports
__all__ = [
    # Integer
    'randint', 'randrange',
    # Float
    'random', 'uniform', 'triangular',
    # Sequences
    'choice', 'choices', 'shuffle', 'sample',
    # Distributions
    'gauss', 'normalvariate', 'expovariate', 'betavariate', 'gammavariate',
    'paretovariate', 'weibullvariate', 'lognormvariate',
    # Bits/bytes
    'getrandbits', 'randbytes',
    # State
    'seed', 'getstate', 'setstate',
    # Class
    'Random',
]
