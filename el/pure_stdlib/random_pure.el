# Pure EL Random Module — PRNG via simple LCG

def create(seed=null):
    if seed == null:
        seed = int(time_now() * 1000000)
    rng = {}
    rng["seed"] = int(seed)
    rng["state"] = int(seed)
    return rng

def next_int(rng):
    rng["state"] = (rng["state"] * 1103515245 + 12345) % 2147483648
    return rng["state"]

def randint(rng, lo, hi):
    r = next_int(rng)
    return lo + (r % (hi - lo + 1))

def random(rng):
    r = next_int(rng)
    return float(r) / 2147483648.0

def choice(rng, seq):
    if len(seq) == 0:
        return null
    idx = randint(rng, 0, len(seq) - 1)
    return seq[idx]

def shuffle(rng, seq):
    n = len(seq)
    i = n - 1
    while i > 0:
        j = randint(rng, 0, i)
        tmp = seq[i]
        seq[i] = seq[j]
        seq[j] = tmp
        i = i - 1
    return seq
