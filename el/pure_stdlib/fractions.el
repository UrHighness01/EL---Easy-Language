# Pure EL implementation of Python's fractions.Fraction: an exact
# rational number, kept normalized (reduced, denominator > 0).

import math

# Matches CPython's sys.hash_info on 64-bit builds (the modulus/inf used by
# int, float, and Fraction's own __hash__ to keep hash(Fraction(n, d)) in
# sync with hash(equal int/float) values).
_PYHASH_MODULUS = 2305843009213693951  # (1 << 61) - 1
_PYHASH_INF = 314159

def _gcd(a, b):
    if a < 0:
        a = -a
    if b < 0:
        b = -b
    while b != 0:
        a, b = b, a % b
    if a == 0:
        return 1
    return a

class Fraction:
    def __init__(numerator=0, denominator=null):
        if denominator is null:
            if isinstance(numerator, float):
                # Exact conversion from a float, like Python's Fraction(x).
                as_ratio = numerator.as_integer_ratio()
                n = as_ratio[0]
                d = as_ratio[1]
            elif isinstance(numerator, Fraction):
                n = numerator.numerator
                d = numerator.denominator
            elif isinstance(numerator, str):
                # Python's Fraction accepts string forms like "3/4",
                # "  -7/8 ", "0.5" and "1e3".
                s = numerator.strip()
                if "/" in s:
                    parts = s.split("/")
                    n = int(parts[0].strip())
                    d = int(parts[1].strip())
                elif "." in s or "e" in s or "E" in s:
                    as_ratio = float(s).as_integer_ratio()
                    n = as_ratio[0]
                    d = as_ratio[1]
                else:
                    n = int(s)
                    d = 1
            else:
                n = numerator
                d = 1
        else:
            n = numerator
            d = denominator

        if d == 0:
            raise ZeroDivisionError("Fraction(" + str(n) + ", 0)")
        if d < 0:
            n = -n
            d = -d
        g = _gcd(n, d)
        self.numerator = n // g
        self.denominator = d // g

    def __repr__():
        return "Fraction(" + str(self.numerator) + ", " + str(self.denominator) + ")"

    def limit_denominator(max_denominator=1000000):
        # Standard continued-fraction best-rational-approximation
        # algorithm, matching real Python's Fraction.limit_denominator.
        if max_denominator < 1:
            raise ValueError("max_denominator should be at least 1")
        if self.denominator <= max_denominator:
            return self
        p0, q0, p1, q1 = 0, 1, 1, 0
        n, d = self.numerator, self.denominator
        while true:
            a = n // d
            q2 = q0 + a * q1
            if q2 > max_denominator:
                break
            p0, q0, p1, q1 = p1, q1, p0 + a * p1, q2
            n, d = d, n - a * d
            if d == 0:
                break
        k = (max_denominator - q0) // q1
        bound1 = Fraction(p0 + k * p1, q0 + k * q1)
        bound2 = Fraction(p1, q1)
        if abs(bound2 - self) <= abs(bound1 - self):
            return bound2
        return bound1

    def __str__():
        if self.denominator == 1:
            return str(self.numerator)
        return str(self.numerator) + "/" + str(self.denominator)

    def __float__():
        return self.numerator / self.denominator

    def as_integer_ratio():
        # (numerator, denominator) in lowest terms with denominator > 0,
        # matching real Python's Fraction.as_integer_ratio() (the
        # Fraction is already kept normalized by __init__, so this is
        # just exposing the two fields as a tuple).
        return (self.numerator, self.denominator)

    def __int__():
        return int(self.numerator / self.denominator)

    def __bool__():
        return self.numerator != 0

    def __hash__():
        # Must stay consistent with __eq__ against int/float: real Python's
        # Fraction uses the same modular-inverse hash algorithm as int/float
        # (numbers.Rational mixin) so that e.g. hash(Fraction(1, 2)) ==
        # hash(0.5) and hash(Fraction(2, 1)) == hash(2). Hashing the raw
        # (numerator, denominator) tuple breaks that contract.
        try:
            dinv = pow(self.denominator, -1, _PYHASH_MODULUS)
        except ValueError:
            hash_ = _PYHASH_INF
        else:
            hash_ = hash((hash(abs(self.numerator)) * dinv) % _PYHASH_MODULUS)
        result = hash_ if self.numerator >= 0 else -hash_
        if result == -1:
            return -2
        return result

    def __add__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return Fraction(self.numerator * other.denominator + other.numerator * self.denominator,
                         self.denominator * other.denominator)

    def __radd__(other):
        return self.__add__(other)

    def __sub__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return Fraction(self.numerator * other.denominator - other.numerator * self.denominator,
                         self.denominator * other.denominator)

    def __rsub__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return other.__sub__(self)

    def __mul__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return Fraction(self.numerator * other.numerator, self.denominator * other.denominator)

    def __rmul__(other):
        return self.__mul__(other)

    def __truediv__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return Fraction(self.numerator * other.denominator, self.denominator * other.numerator)

    def __rtruediv__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return other.__truediv__(self)

    def __neg__():
        return Fraction(-self.numerator, self.denominator)

    def __pos__():
        return Fraction(self.numerator, self.denominator)

    def __abs__():
        return Fraction(abs(self.numerator), self.denominator)

    def __pow__(other):
        if isinstance(other, int):
            if other >= 0:
                return Fraction(self.numerator ** other, self.denominator ** other)
            return Fraction(self.denominator ** (-other), self.numerator ** (-other))
        return float(self) ** other

    def __floordiv__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return (self.numerator * other.denominator) // (self.denominator * other.numerator)

    def __rfloordiv__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return other.__floordiv__(self)

    def __mod__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        q = self.__floordiv__(other)
        return self - other * Fraction(q)

    def __rmod__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return other.__mod__(self)

    def __divmod__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        q = self.__floordiv__(other)
        return (q, self - other * Fraction(q))

    def __rdivmod__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return other.__divmod__(self)

    def __floor__():
        return self.numerator // self.denominator

    def __ceil__():
        return -((-self.numerator) // self.denominator)

    def __trunc__():
        if self.numerator >= 0:
            return self.numerator // self.denominator
        return -((-self.numerator) // self.denominator)

    def __round__(ndigits=null):
        if ndigits is null:
            floor_val = self.numerator // self.denominator
            remainder = self - Fraction(floor_val)
            half = Fraction(1, 2)
            if remainder < half:
                return floor_val
            if remainder > half:
                return floor_val + 1
            if floor_val % 2 == 0:
                return floor_val
            return floor_val + 1
        shift = Fraction(10) ** ndigits
        shifted = self * shift
        rounded = shifted.__round__()
        return Fraction(rounded) / shift

    def __eq__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return self.numerator == other.numerator and self.denominator == other.denominator

    def __lt__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return self.numerator * other.denominator < other.numerator * self.denominator

    def __le__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return self.numerator * other.denominator <= other.numerator * self.denominator

    def __gt__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return self.numerator * other.denominator > other.numerator * self.denominator

    def __ge__(other):
        other = _coerce(other)
        if other is null:
            return NotImplemented
        return self.numerator * other.denominator >= other.numerator * self.denominator

def _coerce(value):
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value, 1)
    if isinstance(value, float):
        return Fraction(value)
    return null

__all__ = ['Fraction']
