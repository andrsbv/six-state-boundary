"""Finite-sample resolution of the XY example. See docs/detection-plan.md."""
import argparse
import csv
from decimal import Decimal, ROUND_CEILING, localcontext
import io
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.stats import binom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate.crossbasis import _accepts_right, _window  # noqa: E402
from sixstate.evidence import MAX_N, RISK  # noqa: E402

BASE = 250_000
PRIMARY = 1_000_000
PAIR = (3921, 3922)
K = 1.05095
SIZES = (10_000, 100_000, PRIMARY, 4_000_000)
STATES = (0, 815, 816, *PAIR, 5000)
DRAWS = 4096
SEED = 20261213
OUTPUT = Path(__file__).resolve().parent / "detection-data"


def inputs(n, h):
    if type(n) is not int or not 1 <= n <= MAX_N:
        raise ValueError(f"events per setting must be an integer in [1, {MAX_N}]")
    if type(h) is not int or not 0 <= h <= 5000:
        raise ValueError("state index must be an integer in [0, 5000]")


def discriminate(n, a, b):
    """Optimal equal-prior accuracy for the fixed nine-setting experiment."""
    inputs(n, a)
    inputs(n, b)
    if a >= b:
        raise ValueError("choose two states in strictly increasing order")
    with localcontext() as ctx:
        # The affinity of the adjacent states is within 3e-12 of one.
        ctx.prec = 60
        p, q = [Decimal(BASE+h)/(2*BASE) for h in (a, b)]
        loss = ((1-p)/(1-q)).ln()
        crossing = n*loss/(loss+(q/p).ln())
        cutoff = int(crossing.to_integral_value(rounding=ROUND_CEILING))
        # Resolve a possible integer tie using exact products only if needed.
        t = round(crossing)
        if abs(crossing-t) < Decimal("1e-45"):
            first = (BASE+a)**t * (BASE-a)**(n-t)
            second = (BASE+b)**t * (BASE-b)**(n-t)
            cutoff = t if second >= first else t+1
        affinity = (p*q).sqrt() + ((1-p)*(1-q)).sqrt()
        log_affinity = 2*affinity.ln()
        bound = Decimal("0.19").ln()/log_affinity
        necessary = int(bound.to_integral_value(rounding=ROUND_CEILING))
        upper = (1+(1-(n*log_affinity).exp()).sqrt())/2
    err_a = float(binom.sf(cutoff-1, n, float(p)))
    err_b = float(binom.cdf(cutoff-1, n, float(q)))
    return dict(n_xy=n, n_total=9*n, a=a, b=b, first_b=cutoff,
                choose_b_given_a=err_a, choose_a_given_b=err_b,
                accuracy=1-(err_a+err_b)/2, accuracy_upper=float(upper),
                necessary_n_xy_95=necessary)


def observation(pair, s):
    """Equal-prior posterior at one agreement count, separate from average accuracy."""
    n, a, b = (pair[key] for key in ("n_xy", "a", "b"))
    if type(s) is not int or not 0 <= s <= n:
        raise ValueError("agreements must be an integer between zero and events")
    with localcontext() as ctx:
        ctx.prec = 60
        gain = (Decimal(BASE+b)/(BASE+a)).ln()
        loss = (Decimal(BASE-a)/(BASE-b)).ln()
        log_ratio = s*gain-(n-s)*loss
        small = (-abs(log_ratio)).exp()
        best = 1/(1+small)
        other = small/(1+small)
    choose_b = s >= pair["first_b"]
    return dict(agreements=s, decision="B" if choose_b else "A",
                log_likelihood_b_over_a=float(log_ratio),
                posterior_a=float(other if choose_b else best),
                posterior_b=float(best if choose_b else other))


def odds(h):
    return ((BASE+h)/(BASE-h))**2


def window(n, k, family):
    """Condition on both XY margins being exactly balanced."""
    if type(n) is not int or n % 2 or not 2 <= n <= MAX_N:
        raise ValueError(f"balanced margins require even events in [2, {MAX_N}]")
    if family not in (9, 18) or not 1 <= k <= 100:
        raise ValueError("choose family 9 or 18 and K in [1, 100]")
    cells = (0, n//2, n//2, 0)
    return _window(cells, k, RISK/(2*family))["range_n00"]


def logsum(v):
    if not len(v):
        return -math.inf
    peak = v.max()
    return float(peak + math.log(np.exp(v-peak).sum()))


def balanced_logmass(n, theta):
    """Normalize every x from 0 through n/2, including very small tails."""
    half = n//2
    root = math.sqrt(theta)
    mode = int((half+1)*root/(1+root))
    x = np.arange(half, dtype=float)
    step = 2*np.log((half-x)/(x+1)) + math.log(theta)
    logp = np.empty(half+1)
    logp[mode] = 0.
    logp[:mode] = -np.cumsum(step[:mode][::-1])[::-1]
    logp[mode+1:] = np.cumsum(step[mode:])
    logp -= logsum(logp)
    return logp


def rates(logp, limits):
    lo, hi = limits
    left, right = logsum(logp[:lo]), logsum(logp[hi+1:])
    inside = logsum(logp[lo:hi+1])
    flag = min(1., math.exp(left)+math.exp(right))
    # Retain small tails even if the displayed rate rounds to one.
    return dict(lo=lo, hi=hi, flag=flag, log10_left=left/math.log(10),
                log10_right=right/math.log(10), log10_pass=min(0., inside)/math.log(10))


def conditional_rows(n, states=STATES, bounds=(1., K), families=(9, 18)):
    windows = {(k, m): window(n, k, m) for k in bounds for m in families}
    for h in states:
        inputs(n, h)
        theta = odds(h)
        logp = balanced_logmass(n, theta)
        for (k, m), limits in windows.items():
            yield dict(n_xy=n, k=k, family=m, source="state", h=h, odds=theta,
                       **rates(logp, limits))
    for k in bounds:
        logp = balanced_logmass(n, k)
        for m in families:
            yield dict(n_xy=n, k=k, family=m, source="null_edge", h="", odds=k,
                       **rates(logp, windows[k, m]))


def draws(h):
    inputs(PRIMARY, h)
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([SEED, h])))
    p, q = (BASE+h)/(4*BASE), (BASE-h)/(4*BASE)
    return rng.multinomial(PRIMARY, [p, q, q, p], size=DRAWS)


def flagged(row):
    a, b, c, d = map(int, row)
    tail = RISK/18
    return (not _accepts_right(a, b, c, d, K, tail)
            or not _accepts_right(b, a, d, c, K, tail))


def random_margins(h):
    hits = sum(map(flagged, draws(h)))
    rate = hits/DRAWS
    return dict(n_xy=PRIMARY, k=K, family=9, h=h, seed=SEED, draws=DRAWS,
                flags=hits, rate=rate, mcse=math.sqrt(rate*(1-rate)/DRAWS))


def studies():
    yield "classification", [discriminate(n, *pair) for n in SIZES
                             for pair in (PAIR, (0, 5000))]
    yield "conditional", [r for n in SIZES for r in conditional_rows(n)]
    yield "random-margins", [random_margins(h) for h in PAIR]


def csv_text(rows):
    output = io.StringIO()
    w = csv.writer(output, lineterminator="\n")
    w.writerow(rows[0].keys())
    for row in rows:
        w.writerow(format(v, ".12g") if isinstance(v, float) else v for v in row.values())
    return output.getvalue()


def verify(text, rows):
    expected = list(csv.reader(io.StringIO(text)))
    if not expected or expected[0] != list(rows[0]) or len(expected) != len(rows)+1:
        raise ValueError("unexpected columns or row count")
    for i, (row, saved) in enumerate(zip(rows, expected[1:]), 2):
        for (key, value), field in zip(row.items(), saved, strict=True):
            if isinstance(value, float):
                # Never equate a small positive event rate or error with zero.
                tol = 1e-12 if key.startswith("log10_") else 0.
                ok = math.isfinite(value) and math.isclose(
                    value, float(field), rel_tol=1e-9, abs_tol=tol)
            else:
                ok = str(value) == field
            if not ok:
                raise ValueError(f"row {i} {key} mismatch, {field} vs {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--write", action="store_true", help="replace study tables")
    action.add_argument("--pair", nargs=2, type=int, metavar=("A", "B"),
                        help="evaluate two state indices in [0, 5000] without simulation")
    parser.add_argument("--events", type=int, help="copies per setting, even for balanced margins")
    parser.add_argument("--agreements", type=int,
                        help="replay the plot at this XY count instead of conditioning on margins")
    parser.add_argument("--k", type=float, help="interaction bound")
    parser.add_argument("--family", type=int, choices=(9, 18), help="number of slots")
    args = parser.parse_args()
    if args.pair is not None:
        n = PRIMARY if args.events is None else args.events
        k = K if args.k is None else args.k
        try:
            pair = discriminate(n, *args.pair)
            if args.agreements is not None:
                if args.k is not None or args.family is not None:
                    parser.error("--agreements does not use --k or --family")
                result = dict(classification=pair, observation=observation(pair, args.agreements))
                print(json.dumps(result, allow_nan=False, indent=2))
                return
            checks = list(conditional_rows(n, args.pair, (k,), (args.family or 9,)))
        except ValueError as exc:
            parser.error(str(exc))
        for row in checks:
            for key, value in row.items():
                if value == -math.inf:  # Empty rejection tail on small supports.
                    row[key] = None
        print(json.dumps(dict(classification=pair, balanced_margins=checks),
                         allow_nan=False, indent=2))
        return
    if any(v is not None for v in (args.k, args.events, args.family, args.agreements)):
        parser.error("custom settings require --pair A B")
    if args.write:
        OUTPUT.mkdir(exist_ok=True)
    for name, rows in studies():
        path = OUTPUT/f"{name}.csv"
        if args.write:
            path.write_text(csv_text(rows), encoding="ascii", newline="\n")
        verify(path.read_text(encoding="ascii"), rows)
        print(f"{name} · {len(rows)} rows verified", flush=True)


if __name__ == "__main__":
    main()
