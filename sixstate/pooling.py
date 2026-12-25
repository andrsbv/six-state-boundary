"""Compare empirical mutual information with and without the axis-pair label."""
from decimal import Decimal, localcontext
from itertools import product

from .crossbasis import _validate
from .residuals import OFF_AXIS

# Each bit exchanges the two outcomes of one local analyzer across ALL its rows.
AXES = ("AX", "AY", "AZ", "BX", "BY", "BZ")
CODES = tuple("".join(bits) for bits in product("01", repeat=len(AXES)))


def information(cells):
    """Empirical mutual information in bits, in 00, 01, 10, 11 order."""
    if len(cells) != 4 or any(type(x) is not int or x < 0 for x in cells) or not sum(cells):
        raise ValueError("expected four nonnegative integer counts with positive total")
    a, b, c, d = cells
    if a*d == b*c:
        return Decimal(0)
    n = sum(cells)
    rows, cols = (a+b, c+d), (a+c, b+d)
    with localcontext() as ctx:
        ctx.prec = 50
        terms = [v * (Decimal(n*v) / (rows[i//2]*cols[i%2])).ln()
                 for i, v in enumerate(cells) if v]
        return sum(terms) / (n * Decimal(2).ln())


def relabel(setting, cells, code):
    """Apply a local row and/or column permutation to a single setting."""
    if code not in CODES or setting not in OFF_AXIS:
        raise ValueError("expected a six-bit code and an off-axis setting")
    row = int(code["XYZ".index(setting[0])])
    col = int(code[3 + "XYZ".index(setting[1])])
    return tuple(cells[i ^ (2*row + col)] for i in range(4))


def scan(table, omit=None):
    """Return a count-weighted conditional value and every pooled alternative."""
    _validate(table)
    active = [k for k in OFF_AXIS if k in table]
    if omit is not None:
        if omit not in active:
            raise ValueError("can only omit an observed off-axis setting")
        active.remove(omit)
    if not active:
        raise ValueError("need at least one off-axis setting")
    total = sum(sum(table[k]) for k in active)
    with localcontext() as ctx:
        ctx.prec = 50
        conditional = sum(sum(table[k])*information(table[k]) for k in active)/total
    pooled = {}
    for code in CODES:
        rows = (relabel(k, table[k], code) for k in active)
        counts = tuple(map(sum, zip(*rows)))
        pooled[code] = (counts, information(counts))
    return conditional, pooled
