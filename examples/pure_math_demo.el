# Demo for pure stdlib math overlay
# Run with EL_PURE_STDLIB=1 (or EL_PURE_STD_MATH=1) to use el/pure_stdlib/math.el instead of FFI math.

import math

def main():
    print('PI =', math.PI)
    print('E =', math.E)
    print('TAU =', math.TAU)
    print('gcd(54, 24) =', math.gcd(54, 24))
    print('lcm(6, 8) =', math.lcm(6, 8))
    print('clamp(10, 0, 5) =', math.clamp(10, 0, 5))
    print('isclose(1.000000001, 1.0) =', math.isclose(1.000000001, 1.0))
    print('fsum([0.1, 0.2, 0.3]) =', math.fsum([0.1, 0.2, 0.3]))
    print('factorial(6) =', math.factorial(6))
    print('perm(5, 3) =', math.perm(5, 3))
    print('comb(5, 2) =', math.comb(5, 2))

main()
