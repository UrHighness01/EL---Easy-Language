# Pure EL implementation of Python's fractions.Fraction: an exact
# rational number, kept normalized (reduced, denominator > 0).

import math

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

    def __str__():
        if self.denominator == 1:
            return str(self.numerator)
        return str(self.numerator) + "/" + str(self.denominator)

    def __float__():
        return self.numerator / self.denominator

    def __int__():
        return int(self.numerator / self.denominator)

    def __bool__():
        return self.numerator != 0

    def __hash__():
        if self.denominator == 1:
            return hash(self.numerator)
        return hash((self.numerator, self.denominator))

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
