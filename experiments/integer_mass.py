"""Outward integer enclosures for binomial probabilities. Standard library only."""
from fractions import Fraction

SCALE = 10**32


class Binomial:
    """Unnormalized masses with success probability yes/(yes+no).

    The mode has weight SCALE. Each step away from it rounds down and up.
    When the lower weight vanishes, the current upper weight bounds every
    remaining term on that side. Charge all omitted mass to an event's upper
    bound and none of it to the lower bound.
    """

    def __init__(self, n, yes, no):
        if any(type(i) is not int for i in (n, yes, no)) or n < 0 or min(yes, no) <= 0:
            raise ValueError("need a nonnegative trial count and positive integer odds")
        mode = (n+1)*yes//(yes+no)
        self.cells = {mode: (SCALE, SCALE)}
        self.omitted = 0
        for step, end in [(-1, -1), (1, n+1)]:
            lo = hi = SCALE
            for s in range(mode+step, end, step):
                if step == 1:
                    top, bottom = (n-s+1)*yes, s*no
                else:
                    top, bottom = (s+1)*no, (n-s)*yes
                if not 0 < top <= bottom:
                    raise ArithmeticError("mass increased away from mode")
                lo = lo*top//bottom
                hi = (hi*top+bottom-1)//bottom
                if lo == 0:
                    self.omitted += hi*abs(end-s)
                    break
                self.cells[s] = (lo, hi)
        self.lower = sum(l for l, _ in self.cells.values())
        self.upper = sum(u for _, u in self.cells.values())+self.omitted

    def probability(self, event):
        lower = sum(l for i, (l, _) in self.cells.items() if event(i))
        upper = sum(u for i, (_, u) in self.cells.items() if event(i))+self.omitted
        return Fraction(lower, self.upper), min(Fraction(1), Fraction(upper, self.lower))


def below(first, second, u, v, cutoff):
    """Enclose P(u X + v Y < cutoff) for two independent binomials."""
    if any(type(k) is not int for k in (u, v, cutoff)) or min(u, v) <= 0:
        raise ValueError("need positive integer weights and an integer cutoff")
    start = min(second.cells)
    count = len(second.cells)
    # A prefix sum replaces the quadratic Cartesian product.
    prefix = [(0, 0)]
    for i in range(start, start+count):
        l, h = second.cells[i]
        p, q = prefix[-1]
        prefix.append((p+l, q+h))
    lo = hi = 0
    for i, (l, h) in first.cells.items():
        last = (cutoff-1-u*i)//v
        a, b = prefix[min(count, max(0, last-start+1))]
        lo += l*a
        hi += h*b
    hi += first.upper*second.upper - (
        (first.upper-first.omitted)*(second.upper-second.omitted))
    return (Fraction(lo, first.upper*second.upper),
            min(Fraction(1), Fraction(hi, first.lower*second.lower)))


def bayes_bounds(first, second):
    """Equal-prior optimum from half the sum of pointwise larger masses."""
    lo = hi = 0
    for s in first.cells.keys() | second.cells.keys():
        a, b = first.cells.get(s, (0, 0))
        c, d = second.cells.get(s, (0, 0))
        lo += max(a*second.upper, c*first.upper)
        hi += max(b*second.lower, d*first.lower)
    hi += first.omitted*second.lower + second.omitted*first.lower
    return (Fraction(lo, 2*first.upper*second.upper),
            min(Fraction(1), Fraction(hi, 2*first.lower*second.lower)))


def decimal_bounds(lo, hi, digits=12):
    scale = 10**digits

    def render(units):
        # Split the magnitude only after rounding the signed endpoint.
        sign = "-" if units < 0 else ""
        whole, part = divmod(abs(units), scale)
        return f"{sign}{whole}.{part:0{digits}d}"

    return [render(lo*scale//1), render(-((-hi*scale)//1))]
