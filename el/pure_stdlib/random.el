# Pure EL random - drop-in-style replacement for Python's random module.
# Uses a splitmix64-style PRNG (not Python's Mersenne Twister, so exact
# sequences differ, but ranges/types/reproducibility-under-same-seed
# all match, which is all any test can reasonably check for randomness).

import time
import math

_MASK64 = (1 << 64) - 1

def _default_seed():
    t = time.time()
    return int(t * 1000000) & _MASK64

_state = [_default_seed()]

def seed(a=null):
    if a is null:
        _state[0] = _default_seed()
    elif type(a) == "str":
        h = 0
        for ch in a:
            h = (h * 31 + ord(ch)) & _MASK64
        _state[0] = h
    else:
        _state[0] = int(a) & _MASK64

def _next_u64():
    _state[0] = (_state[0] + 0x9E3779B97F4A7C15) & _MASK64
    z = _state[0]
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK64
    z = z ^ (z >> 31)
    return z

def random():
    # Top 53 bits, scaled to [0.0, 1.0), matching the precision of a
    # Python float's mantissa.
    return (_next_u64() >> 11) / 9007199254740992.0

def getstate():
    return _state[0]

def setstate(state):
    _state[0] = state & _MASK64

def randint(a, b):
    if b < a:
        raise ValueError("empty range for randrange()")
    return a + int(random() * (b - a + 1))

def randrange(start, stop=null, step=1):
    if stop is null:
        lo = 0
        hi = start
    else:
        lo = start
        hi = stop
    if step == 0:
        raise ValueError("zero step for randrange()")
    if step > 0:
        n = (hi - lo + step - 1) // step
    else:
        n = (lo - hi - step - 1) // (-step)
    if n <= 0:
        raise ValueError("empty range for randrange()")
    return lo + step * int(random() * n)

def uniform(a, b):
    return a + (b - a) * random()

def triangular(low=0.0, high=1.0, mode=null):
    if mode is null:
        mode = (low + high) / 2.0
    u = random()
    c = (mode - low) / (high - low)
    if u <= c:
        return low + (high - low) * (u * c) ** 0.5
    return high - (high - low) * ((1 - u) * (1 - c)) ** 0.5

def choice(seq):
    if len(seq) == 0:
        raise IndexError("Cannot choose from an empty sequence")
    return seq[randint(0, len(seq) - 1)]

def choices(population, weights=null, cum_weights=null, k=1):
    n = len(population)
    result = []
    if weights is null and cum_weights is null:
        i = 0
        while i < k:
            result.append(population[randint(0, n - 1)])
            i = i + 1
        return result
    if cum_weights is not null:
        # Pre-computed cumulative weights, used directly (mutually
        # exclusive with weights, like real Python's random.choices()).
        cumulative = cum_weights
        total = cumulative[len(cumulative) - 1]
    else:
        total = sum(weights)
        cumulative = []
        running = 0
        for w in weights:
            running = running + w
            cumulative.append(running)
    i = 0
    while i < k:
        r = random() * total
        j = 0
        while j < n - 1 and cumulative[j] <= r:
            j = j + 1
        result.append(population[j])
        i = i + 1
    return result

def shuffle(seq):
    i = len(seq) - 1
    while i > 0:
        j = randint(0, i)
        tmp = seq[i]
        seq[i] = seq[j]
        seq[j] = tmp
        i = i - 1

def sample(population, k, counts=null):
    pool = list(population)
    if counts is not null:
        # Expand each element by its repeat count first, matching real
        # Python's random.sample(counts=...) semantics (the exact draw
        # sequence still differs, like the rest of this PRNG).
        expanded = []
        i = 0
        while i < len(pool):
            c = 0
            while c < counts[i]:
                expanded.append(pool[i])
                c = c + 1
            i = i + 1
        pool = expanded
    n = len(pool)
    if k < 0 or k > n:
        raise ValueError("Sample larger than population or is negative")
    shuffle(pool)
    return pool[0:k]

def gauss(mu, sigma):
    u1 = random()
    u2 = random()
    z = (-2.0 * math.log(u1)) ** 0.5 * math.cos(2.0 * 3.141592653589793 * u2)
    return mu + z * sigma

def normalvariate(mu, sigma):
    return gauss(mu, sigma)

def expovariate(lambd):
    return -math.log(1.0 - random()) / lambd

def getrandbits(k):
    k = int(k)
    if k < 0:
        raise ValueError("number of bits must be non-negative")
    if k == 0:
        return 0
    result = 0
    bits = 0
    while bits < k:
        result = (result << 64) | _next_u64()
        bits = bits + 64
    return result >> (bits - k)

def randbytes(n):
    n = int(n)
    if n < 0:
        raise ValueError("number of bytes must be non-negative")
    out = []
    i = 0
    while i < n:
        out.append(int(random() * 256))
        i = i + 1
    return bytes(out)

def gammavariate(alpha, beta):
    if alpha <= 0 or beta <= 0:
        raise ValueError("gammavariate: alpha and beta must be > 0.0")
    if alpha < 1.0:
        u = random()
        return gammavariate(alpha + 1.0, beta) * (u ** (1.0 / alpha))
    b = alpha - 1.0 / 3.0
    c = 1.0 / (9.0 * b) ** 0.5
    while true:
        x = gauss(0.0, 1.0)
        v = (1.0 + c * x) ** 3
        if v <= 0:
            continue
        u = random()
        if u < 1.0 - 0.0331 * (x ** 4):
            return b * v * beta
        if math.log(u) < 0.5 * x * x + b * (1.0 - v + math.log(v)):
            return b * v * beta

def betavariate(alpha, beta):
    if alpha <= 0 or beta <= 0:
        raise ValueError("betavariate: alpha and beta must be > 0.0")
    y = gammavariate(alpha, 1.0)
    if y == 0.0:
        return 0.0
    return y / (y + gammavariate(beta, 1.0))

def paretovariate(alpha):
    if alpha <= 0:
        raise ValueError("paretovariate: alpha must be > 0.0")
    u = 1.0 - random()
    return 1.0 / (u ** (1.0 / alpha))

def weibullvariate(alpha, beta):
    if alpha <= 0 or beta <= 0:
        raise ValueError("weibullvariate: alpha and beta must be > 0.0")
    u = 1.0 - random()
    return alpha * (-math.log(u)) ** (1.0 / beta)

def lognormvariate(mu, sigma):
    return math.exp(gauss(mu, sigma))

class Random:
    # An independent, seedable generator instance (e.g. `rng =
    # random.Random(42)`), rather than the module-level shared state the
    # plain functions above all use - same splitmix64-style PRNG, just
    # scoped to this instance's own _state instead of the module global.
    def __init__(seed_value=null):
        if seed_value is null:
            self._state = _default_seed()
        elif type(seed_value) == "str":
            h = 0
            for ch in seed_value:
                h = (h * 31 + ord(ch)) & _MASK64
            self._state = h
        else:
            self._state = int(seed_value) & _MASK64

    def seed(a=null):
        if a is null:
            self._state = _default_seed()
        elif type(a) == "str":
            h = 0
            for ch in a:
                h = (h * 31 + ord(ch)) & _MASK64
            self._state = h
        else:
            self._state = int(a) & _MASK64

    def _next_u64():
        self._state = (self._state + 0x9E3779B97F4A7C15) & _MASK64
        z = self._state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK64
        z = z ^ (z >> 31)
        return z

    def random():
        return (self._next_u64() >> 11) / 9007199254740992.0

    def getstate():
        return self._state

    def setstate(state):
        self._state = state & _MASK64

    def randint(a, b):
        if b < a:
            raise ValueError("empty range for randrange()")
        return a + int(self.random() * (b - a + 1))

    def randrange(start, stop=null, step=1):
        if stop is null:
            lo = 0
            hi = start
        else:
            lo = start
            hi = stop
        if step == 0:
            raise ValueError("zero step for randrange()")
        if step > 0:
            n = (hi - lo + step - 1) // step
        else:
            n = (lo - hi - step - 1) // (-step)
        if n <= 0:
            raise ValueError("empty range for randrange()")
        return lo + step * int(self.random() * n)

    def uniform(a, b):
        return a + (b - a) * self.random()

    def choice(seq):
        if len(seq) == 0:
            raise IndexError("Cannot choose from an empty sequence")
        return seq[self.randint(0, len(seq) - 1)]

    def choices(population, weights=null, k=1):
        n = len(population)
        result = []
        if weights is null:
            i = 0
            while i < k:
                result.append(population[self.randint(0, n - 1)])
                i = i + 1
            return result
        total = sum(weights)
        cumulative = []
        running = 0
        for w in weights:
            running = running + w
            cumulative.append(running)
        i = 0
        while i < k:
            r = self.random() * total
            j = 0
            while j < n - 1 and cumulative[j] <= r:
                j = j + 1
            result.append(population[j])
            i = i + 1
        return result

    def shuffle(seq):
        i = len(seq) - 1
        while i > 0:
            j = self.randint(0, i)
            tmp = seq[i]
            seq[i] = seq[j]
            seq[j] = tmp
            i = i - 1

    def sample(population, k, counts=null):
        pool = list(population)
        if counts is not null:
            expanded = []
            i = 0
            while i < len(pool):
                c = 0
                while c < counts[i]:
                    expanded.append(pool[i])
                    c = c + 1
                i = i + 1
            pool = expanded
        n = len(pool)
        if k < 0 or k > n:
            raise ValueError("Sample larger than population or is negative")
        self.shuffle(pool)
        return pool[0:k]

    def gauss(mu, sigma):
        u1 = self.random()
        u2 = self.random()
        z = (-2.0 * math.log(u1)) ** 0.5 * math.cos(2.0 * 3.141592653589793 * u2)
        return mu + z * sigma


__all__ = ['random', 'seed', 'getstate', 'setstate', 'randint', 'randrange', 'uniform', 'triangular', 'choice', 'choices', 'shuffle', 'sample', 'gauss', 'normalvariate', 'expovariate', 'getrandbits', 'randbytes', 'gammavariate', 'betavariate', 'paretovariate', 'weibullvariate', 'lognormvariate', 'Random']
