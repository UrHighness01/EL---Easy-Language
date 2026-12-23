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
    return a + int(random() * (b - a + 1))

def randrange(start, stop=null, step=1):
    if stop is null:
        lo = 0
        hi = start
    else:
        lo = start
        hi = stop
    n = (hi - lo + step - 1) // step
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
    return seq[randint(0, len(seq) - 1)]

def choices(population, weights=null, k=1):
    n = len(population)
    result = []
    if weights is null:
        i = 0
        while i < k:
            result.append(population[randint(0, n - 1)])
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

def sample(population, k):
    pool = list(population)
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

__all__ = ['random', 'seed', 'getstate', 'setstate', 'randint', 'randrange', 'uniform', 'triangular', 'choice', 'choices', 'shuffle', 'sample', 'gauss', 'normalvariate', 'expovariate']
