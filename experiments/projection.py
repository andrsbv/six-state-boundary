"""Paired evaluation of three fixed-grid rules. See docs/protocol.md."""
import argparse
import math
from pathlib import Path

import numpy as np

from study import LOOKS, RISK, export, margins, pauli, planned_intervals, score

LARGEST = (.30, .34, .40, .46)
TARGETS = (-.030, -.012, -.006, -.0025, 0., .0025, .006, .012, .030)
METHODS = ("exact", "box", "projected")
N = 4096
TOL = 1e-10


def design():
    for t in LARGEST:
        for d in TARGETS:
            s = 1 - math.sqrt(t*(1-t) + d)
            a = (t - s/2) / 2
            q = np.array([s/2 - a, s/2 + a, t])
            assert q.max() == t and pauli(q).min() >= 0 and abs(score(q) - d) < 1e-13
            yield t, d, q


def bands(s, n):
    """Shape (trials,3 axes) in, one triple (lower, upper, valid) per method out."""
    x = s/n
    for method in METHODS:
        if method == "exact":
            counts, ids = np.unique(s.ravel(), return_inverse=True)
            ends = planned_intervals(counts, n)
            lo, hi = (part[ids].reshape(s.shape) for part in ends)
        else:
            multiplier = 12 if method == "projected" else 6
            r = math.sqrt(math.log(multiplier*len(LOOKS)/RISK)/(2*n))
            lo, hi = np.maximum(0., x-r), x+r
        hi = np.minimum(.5, hi)
        valid = ((lo <= hi) & (lo <= hi.sum(axis=1, keepdims=True)-hi+1e-13)).all(axis=1)
        if method == "projected":
            a = 1 - 2*lo
            b = 1 - lo.sum(axis=1, keepdims=True) + lo
            width = r * np.sqrt(a*a + 8*b*b)
            mid = margins(x)
            yield (mid-width).max(1) - 5*r*r, (mid+width).max(1), valid
        else:
            yield score(hi), score(lo), valid


def simulate(q, d, trials, rng):
    s = np.zeros((trials, 3), dtype=np.int64)
    calls = np.zeros_like(s, dtype=np.int8)
    cost = np.full_like(s, LOOKS[-1])
    incompatible = np.zeros_like(s)
    previous = 0
    for total in LOOKS:
        n = total // 3
        # Always draw the entire block, preserving paired prefixes and trial IDs.
        s += rng.binomial(n-previous, q, size=s.shape)
        previous = n
        for j, (lower, upper, valid) in enumerate(bands(s, n)):
            active = calls[:, j] == 0
            incompatible[:, j] += active & ~valid
            stop = active & valid & ((lower > TOL) | (upper < -TOL))
            calls[stop, j] = np.where(lower[stop] > TOL, 1, -1)
            cost[stop, j] = total
    return cost, calls == 0, (calls != 0) & (calls != np.sign(d)), incompatible


def summarize(label, seed, runs):
    cost, abstain, wrong, invalid = (np.stack(a) for a in zip(*runs))
    reference = cost[:, :, 0]
    candidate = cost[:, :, 2]
    ratio = candidate.mean()/reference.mean()
    z = (ratio*reference - candidate)/reference.mean()
    se = np.sqrt(z.var(axis=1, ddof=1).sum()/cost.shape[1])/cost.shape[0]
    out = dict(group=label, seed=seed, channels=len(runs), pairs=reference.size,
               saving_pct=round(100*(1-ratio), 6), mcse_pct=round(100*se, 6),
               low_pct=round(100*(1-ratio-1.96*se), 6),
               high_pct=round(100*(1-ratio+1.96*se), 6))
    for j, method in enumerate(METHODS):
        out[f"{method}_mean"] = round(cost[:, :, j].mean(), 4)
        for metric, vals in (("unresolved", abstain), ("wrong", wrong), ("incompatible", invalid)):
            out[f"{method}_{metric}"] = int(vals[:, :, j].sum())
    return out


def ledger(label, seed, cost):
    """Decompose the paired cost difference without rerunning either method.

    After checkpoint t only trajectories with charged cost > t buy the next block.
    The shared first block cancels, as do all blocks bought by both methods.
    A stop at the cap and a censored path have identical charged costs here.
    """
    rows = []
    for t, next_t in zip(LOOKS, LOOKS[1:]):
        ref = cost[:, 0] > t
        alt = cost[:, 2] > t
        cp_only = int(np.sum(ref & ~alt))
        projected_only = int(np.sum(alt & ~ref))
        rows.append(dict(group=label, seed=seed, trials=len(cost), after_pairs=t,
                         next_pairs=next_t-t, both=int(np.sum(ref & alt)),
                         cp_only=cp_only, projected_only=projected_only,
                         extra_pairs=(projected_only-cp_only)*(next_t-t)))
    delta = int(np.sum(cost[:, 2] - cost[:, 0]))
    if sum(r["extra_pairs"] for r in rows) != delta:
        raise ValueError("Paired cost identity failed")
    return rows


def run(seed, trials=N, *, checkpoints=None):
    detail, groups = [], {}
    for k, (t, d, q) in enumerate(design()):
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, k])))
        result = simulate(q, d, trials, rng)
        label = f"t={t:.2f},d={d:+.4f}"
        if checkpoints is not None:
            checkpoints.extend(ledger(label, seed, result[0]))
        row = summarize(label, seed, [result])
        row.update(qx=round(q[0], 14), qy=round(q[1], 14), qz=t, target=d)
        detail.append(row)
        for group in (["boundary"] if not d else ["primary", f"abs={abs(d):.4f}"]):
            groups.setdefault(group, []).append(result)
    return detail, [summarize(k, seed, v) for k, v in groups.items()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=168237)
    parser.add_argument("--out", type=Path, default=Path("replication"))
    args = parser.parse_args()
    if args.seed < 0:
        parser.error("use a nonnegative seed")
    checkpoints = []
    rows, summary = run(args.seed, checkpoints=checkpoints)
    args.out.mkdir(exist_ok=True, parents=True)
    export(args.out, "projection.csv", rows)
    export(args.out, "projection-groups.csv", summary)
    export(args.out, "projection-steps.csv", checkpoints)
    print(summary[0])
