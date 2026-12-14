"""A drifting half turn in the 9M-pair, 3-degree analyzer experiment.

See docs/pulse.md. All decisions, certificates and comparisons use integers
and fractions. Angles use millidegrees for rotation and microdegrees for phase.
"""
import argparse
import csv
from fractions import Fraction as F
from functools import lru_cache
from io import StringIO
import json
from math import ceil
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.axis_drift import T, bracket, down, trig, trig_micro, up  # noqa: E402
from experiments.parity import BASE, Design, cdf_upper, event_ceiling, ideal  # noqa: E402
from experiments.robust_parity import cdf_lower, sqrt_down  # noqa: E402

OUTPUT = Path(__file__).with_name("pulse.csv")
N, GAP, ALPHA = 9_000_000, 81, 3_000_000
A, B = Design(N, GAP).indices
EA, EB = F(A, BASE), F(B, BASE)
ROTATIONS = (0, 1000, 2000, 2500, 3000, 3500, 4000, 5000)
PHASES = (*range(0, 2001, 250), 2500, 3000)
PPM = 1_000_000
HALF = PPM//2


def validate(rotation, phase):
    for name, value, limit in (("rotation_mdeg", rotation, ROTATIONS[-1]),
                               ("phase_udeg", phase, PHASES[-1])):
        if type(value) is not int or not 0 <= value <= limit:
            raise ValueError(f"{name} must be an integer in [0, {limit}]")


def sqrt_up(x):
    return sqrt_down(x) + F(1, 10**12)


def weight(rotation):
    return (1-trig(rotation)[0][0])/2


def balanced_ppm(rotation):
    """Equalize the two signed residuals, then round to a realizable coin."""
    validate(rotation, 0)
    return round(PPM*(1-T)/(2*(1-T)-weight(rotation)))


def envelope(rotation, phase, ppm):
    """Uniform bounds on A's mean, B's mean, variance and absolute centered score."""
    validate(rotation, phase)
    if type(ppm) is not int or not 0 <= ppm <= PPM:
        raise ValueError("pulse probability must be an integer in parts per million")
    p = F(ppm, PPM)
    w = weight(rotation)
    (cos_lo, _), (_, sin_hi) = trig_micro(ALPHA)
    # Evaluate both endpoints with the probability actually used.
    k = (1-2*p)*(1-T)
    residual = T*max(abs(k), abs(k+2*p*w))
    h = 2*p*trig_micro(phase)[1][1]*(T*(1-T)+EB*trig_micro(ALPHA+phase)[1][1])
    a_hi = min(EA+residual*sin_hi, sqrt_up(EA**2+residual**2)) + h
    b_lo = EB*cos_lo-residual*sin_hi-h
    mean_abs = EB+residual*sin_hi+h
    v_lo = 1-T*T-mean_abs**2
    v_hi = 1-T*T+4*T*T*p*w
    return a_hi, b_lo, v_lo, v_hi, 1+T+mean_abs


def rule(rotation, phase, ppm):
    a_hi, b_lo, v_lo, v_hi, bound = envelope(rotation, phase, ppm)
    if not (v_hi >= v_lo > 0 and b_lo > a_hi):
        raise ArithmeticError("no positive variance or contrast in the proof")
    threshold = ceil(50*N*(a_hi+b_lo)/2)
    z = sqrt_down(N*(b_lo-a_hi)**2/(4*v_hi))
    penalty = F(56, 100)*bound/sqrt_down(N*v_lo)
    return threshold, cdf_lower(z)-penalty


def score_constants(phase):
    """Outward bounds for the linear path between the two schedule mixtures."""
    validate(0, phase)
    (c_lo, c_hi), (s_lo, s_hi) = trig_micro(phase)
    r_lo, r_hi = trig_micro(ALPHA-phase)[0]
    if r_lo*EB <= EA:
        raise ArithmeticError("endpoint ordering changed")
    u_lo, u_hi = (r_lo*EB-EA)*c_lo, (r_hi*EB-EA)*c_hi
    magnitude = variance = F(0)
    for z in (-1, 1):
        d, background = 1+z*T, (1+z)*T
        lo = u_lo-background*(1+r_hi)*s_hi
        hi = u_hi-background*(1+r_lo)*s_lo
        slope = max(abs(lo), abs(hi))/(EB-EA)
        limit = EB+background*s_hi
        if not limit < d:
            raise ArithmeticError("path has a zero mass")
        magnitude = max(magnitude, slope/(d-limit))
        variance += slope**2*d/(2*(d*d-limit*limit))
    return magnitude, sqrt_up(variance)


@lru_cache(maxsize=256)
def upper(phase):
    """Any adaptive policy and decoder, including one retaining the pulse record."""
    c, s = score_constants(phase)
    z = s*sqrt_up(F(N+1))*(EB-EA)/2
    penalty = (c+2*F(798, 1000)*s)*(1+(N-1).bit_length())*(EB-EA)/48
    return min(F(1), cdf_upper(z)+penalty)


@lru_cache(maxsize=1)
def references():
    return down(ideal(N, GAP)[0][0]), up(event_ceiling(N, A, B))


def record(rotation, phase):
    validate(rotation, phase)
    ppm = balanced_ppm(rotation)
    cutoff, lower = rule(rotation, phase, ppm)
    fair_cutoff, fair_lower = rule(rotation, phase, HALF)
    xy, cap = references()
    lo, fair, hi = down(lower), down(fair_lower), up(upper(phase))
    if not F(1, 2) <= min(lower, fair_lower) <= max(lower, fair_lower) <= upper(phase) <= 1:
        raise ArithmeticError("invalid enclosure")
    comparison = ("beats_separable" if max(F(lo), F(fair)) > F(cap)
                  else "xy_better" if F(hi) < F(xy) else "unresolved")
    return dict(rotation_mdeg=rotation, phase_udeg=phase, pulse_ppm=ppm,
                first_b=cutoff, fair_first_b=fair_cutoff, balanced_lo=lo, fair_lo=fair,
                policy_hi=hi, xy_lo=xy, separable_hi=cap, comparison=comparison)


def decide(row, counts, *, fair=False):
    if (len(counts) != 4 or any(type(k) is not int or k < 0 for k in counts)
            or sum(counts) != N):
        raise ValueError(f"four nonnegative integer counts must sum to {N}")
    pp, pm, mp, mm = counts
    score = 27*(pp-pm)+73*(mp-mm)
    cutoff = row["fair_first_b" if fair else "first_b"]
    return dict(pulse_ppm=HALF if fair else row["pulse_ppm"], score=score,
                first_b=cutoff, decision="B" if score >= cutoff else "A")


def fair_threshold_upper():
    """Any cutoff of this score, fair independent pulses, D=3 degrees, phase zero.

    Choose fixed analyzer angles +1 and -3 degrees respectively. The actual
    rotation error is +3 degrees for both. Bound the two different normal
    scales by the same one before maximizing over *all* thresholds.
    """
    (c1, _), (s1, _) = trig(1000)
    (_, c3), (s3, _) = trig(3000)
    w_lo = (1-c3)/2
    gap_hi = EB*c3-EA*c1-T*w_lo*(s1+s3)
    _, _, v_lo, v_hi, bound = envelope(3000, 0, HALF)
    z = sqrt_up(N*gap_hi**2/(4*v_lo))
    scale_cost = (sqrt_up(v_hi/v_lo)-1)/4
    return cdf_upper(z) + scale_cost + F(56, 100)*bound/sqrt_down(N*v_lo)


def witnesses():
    """Refine sufficient points only. No optimality of a rounded rule is assumed."""
    xy, cap = map(F, references())

    def wins(d, g, fair=False):
        ppm = HALF if fair else balanced_ppm(d)
        return F(down(rule(d, g, ppm)[1])) > cap

    def last_win(d):
        if not wins(d, 0):
            return None
        return bracket(lambda g: not wins(d, g), right=PHASES[-1])-1

    def rotation_win(fair):
        return bracket(lambda d: not wins(d, 0, fair), right=ROTATIONS[-1])-1

    loss = bracket(lambda g: F(up(upper(g))) < xy, right=PHASES[-1])
    return dict(fair_mdeg=rotation_win(True), balanced_mdeg=rotation_win(False),
                fair_threshold_hi_at_3=up(fair_threshold_upper()),
                phase_win_udeg={d: last_win(d) for d in ROTATIONS},
                phase_loss_udeg=loss, loss_hi=up(upper(loss)))


def matched(phase=2000):
    """Same average gate fidelity at the two endpoints, opposite comparisons."""
    validate(0, phase)
    if phase % 500:
        raise ValueError("matching on the millidegree grid requires a multiple of 500")
    lo, hi = trig_micro(phase)[1]
    return dict(infidelity=[down(2*lo**2/3), up(2*hi**2/3)],
                rotation=record(2*phase//1000, 0), phase=record(0, phase))


def grid():
    buffer = StringIO()
    rows = [record(d, g) for d in ROTATIONS for g in PHASES]
    writer = csv.DictWriter(buffer, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--check", action="store_true", help="recompute the published CSV")
    actions.add_argument("--write", action="store_true", help="write the CSV")
    actions.add_argument("--witnesses", action="store_true", help="refine comparison points")
    actions.add_argument("--matched", action="store_true", help="compare equal gate infidelities")
    parser.add_argument("--rotation-mdeg", type=int, help="absolute rotation error, default 3000")
    parser.add_argument("--phase-udeg", type=int, help="absolute axis error, default 0")
    parser.add_argument("--counts", nargs=4, type=int, metavar=("PP", "PM", "MP", "MM"),
                        help="corrected counts with ZZ first, balanced coin by default")
    parser.add_argument("--fair", action="store_true", help="classify counts from fair control")
    args = parser.parse_args()
    if args.check or args.write or args.witnesses or args.matched:
        if args.fair or any(x is not None for x in (args.rotation_mdeg, args.phase_udeg, args.counts)):
            parser.error("this mode takes no additional inputs")
        if args.matched or args.witnesses:
            print(json.dumps(matched() if args.matched else witnesses(), indent=2))
            return
        text = grid()
        if args.write:
            OUTPUT.write_text(text, encoding="ascii", newline="\n")
        if text != OUTPUT.read_text(encoding="ascii"):
            raise SystemExit("pulse.csv differs from the recomputed grid")
        print(OUTPUT.name, len(text.splitlines())-1, "rows checked")
        return
    if args.fair and args.counts is None:
        parser.error("--fair requires --counts")
    try:
        row = record(3000 if args.rotation_mdeg is None else args.rotation_mdeg,
                     0 if args.phase_udeg is None else args.phase_udeg)
        if args.counts is not None:
            row["classification"] = decide(row, args.counts, fair=args.fair)
        print(json.dumps(row, indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
