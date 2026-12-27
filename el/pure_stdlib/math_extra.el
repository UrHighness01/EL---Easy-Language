# Pure EL Math Extra Module

def clamp(val, lo, hi):
    v = float(val)
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v

def lerp(a, b, t):
    return float(a) + (float(b) - float(a)) * float(t)

def map_range(val, in_lo, in_hi, out_lo, out_hi):
    v = float(val)
    return out_lo + (v - in_lo) * (out_hi - out_lo) / (in_hi - in_lo)

def is_even(n):
    return int(n) % 2 == 0

def is_odd(n):
    return int(n) % 2 == 1

def sign(n):
    v = float(n)
    if v > 0:
        return 1
    if v < 0:
        return -1
    return 0

def factorial(n):
    f = 1
    i = 2
    while i <= int(n):
        f = f * i
        i = i + 1
    return f

def gcd(a, b):
    x = abs(int(a))
    y = abs(int(b))
    while y != 0:
        t = x % y
        x = y
        y = t
    return x

def lcm(a, b):
    g = gcd(a, b)
    if g == 0:
        return 0
    return abs(int(a) * int(b)) // g
