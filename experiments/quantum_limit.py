"""Conservative discrimination bound for arbitrary joint measurements.

Pure integer computation. This exploratory extension is separate from the
planned nine-setting study. See docs/resolution.md for the block derivation.
"""
from fractions import Fraction
from math import isqrt

BASE = 250_000
SCALE = 10**30


def fidelity_floor(a, b):
    """A lower bound on root fidelity in units of 1/SCALE."""
    if any(type(h) is not int or not 0 <= h <= 5000 for h in (a, b)):
        raise ValueError("state indices must be integers in [0, 5000]")
    total = 0
    for u, v in [(365000, 230000), (135000, 0)]:
        da = u*u-v*v-a*a
        db = u*u-v*v-b*b
        inner = isqrt(da*db*SCALE**4)
        total += isqrt(2*((u*u+v*v+a*b)*SCALE**2 + inner))
    return total//(4*BASE)


def power_floor(value, exponent):
    """Round every product down, keeping integers bounded in size."""
    if (type(value) is not int or not 0 <= value <= SCALE
            or type(exponent) is not int or exponent < 0):
        raise ValueError("need a scaled probability and nonnegative integer exponent")
    result = SCALE
    while exponent:
        if exponent & 1:
            result = result*value//SCALE
        value = value*value//SCALE
        exponent >>= 1
    return result


def accuracy_ceiling(a, b, copies):
    """Rational upper bound on optimal success with equal priors and IID copies."""
    if type(copies) is not int or copies < 1:
        raise ValueError("copies must be a positive integer")
    f2 = power_floor(fidelity_floor(a, b), 2*copies)
    radicand = (SCALE-f2)*SCALE
    root = isqrt(radicand)
    root += int(root*root < radicand)
    return Fraction(SCALE+root, 2*SCALE)


if __name__ == "__main__":
    cap = accuracy_ceiling(3921, 3922, 9_000_000)
    print("9,000,000 copies, arbitrary measurement, equal priors")
    print("Upper bound (rational):", cap)
    print("Accuracy below 50.338%:", cap < Fraction(50338, 100000))
