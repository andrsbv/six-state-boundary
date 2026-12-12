"""Finite evidence for the sign of a six-state asymptotic criterion.

Synthetic calibration study only. There is no key generation, security
parameter for a finite QKD session or interaction with quantum devices.
See README.md for the assumptions, derivation and sources.
"""
import argparse
import csv
import math
from pathlib import Path

import numpy as np
from scipy.special import betaln, betaincinv, xlogy

QSTAR = (5 - math.sqrt(5)) / 10
CASES = {
    "A": (.28, .28, .28),
    "B": (.23, .28, .33),
    "C": (.25, .28, .31),
    "D": (QSTAR, QSTAR, QSTAR),
    "E": (.22, .22, .22),
}
LOOKS = [3000 * 2**j for j in range(11)]
POLICIES = ["uniform", "adaptive", "planned"]
RISK = .01
SEED = 20261211


def pauli(q):
    """Map the three matched-basis error rates to weights in I,X,Y,Z order."""
    q = np.asarray(q, dtype=float)
    h = q.sum(axis=-1, keepdims=True) / 2
    return np.concatenate((1 - h, h - q), axis=-1)


def margins(q):
    q = np.asarray(q, dtype=float)
    return (1 - q.sum(axis=-1, keepdims=True) + q)**2 - q*(1-q)


def score(q):
    return np.max(margins(q), axis=-1)


def plugin_positive(s, n):
    """Strict sign test for the unprotected equal-count first look.

    Use integers to avoid rounding a strict equality above zero. This rule
    applies the polynomial even when empirical frequencies are nonphysical.
    """
    s = np.asarray(s, np.int64)
    if not 0 < n <= 1_000_000_000 or np.any((s < 0) | (s > n)):
        raise ValueError("Counts must lie in [0,n] with n <= 10^9")
    return np.max((n - s.sum(axis=-1, keepdims=True) + s)**2 - s*(n-s), axis=-1) > 0


def intervals(s, n, alpha=RISK):
    """Invert Jeffreys-mixture likelihood ratios for three Bernoulli streams.

    Return the outward bisection brackets on [0,1]. The caller intersects
    them with the domain. The per-stream threshold is 3/alpha, once for all
    times, including predictable allocation. Calculations use float64.
    """
    s, n = np.broadcast_arrays(np.asarray(s, float), np.asarray(n, float))
    if not 0 < alpha < 1 or np.any((s < 0) | (s > n) | (n <= 0)):
        raise ValueError("Invalid alpha or counts")
    phat = s / n
    f = n - s
    offset = betaln(s + .5, f + .5) - betaln(.5, .5) - math.log(3/alpha)
    # Left and right roots are handled simultaneously. The likelihood ratio
    # is convex in log scale with a minimum at the empirical mean.
    inside = np.stack([phat, phat])
    outside = np.stack([np.zeros_like(s), np.ones_like(s)])
    for _ in range(42):
        mid = (inside + outside) * .5
        keep = offset - xlogy(s, mid) - xlogy(f, 1-mid) <= 0
        inside = np.where(keep, mid, inside)
        outside = np.where(keep, outside, mid)
    return outside[0], outside[1]


def planned_intervals(s, n):
    # Only for the predeclared uniform look schedule. Union bound over
    # 3 axes and 11 looks. Two equal Clopper-Pearson tails per interval.
    tail = RISK / (2 * 3 * len(LOOKS))
    lo = np.where(s == 0, 0., betaincinv(np.maximum(1,s), n-s+1, tail))
    hi = np.where(s == n, 1., betaincinv(s+1, np.maximum(1,n-s), 1-tail))
    return lo, hi


def decide(s, n, policy="uniform"):
    lo, hi = planned_intervals(s,n) if policy == "planned" else intervals(s,n)
    hi = np.minimum(hi, .5)
    # Physical Pauli channels are a subset of this box. On the entire
    # box, the score is non-increasing in each coordinate.
    lower, upper = score(hi), score(lo)
    decision = np.where(lower > 1e-11, 1, np.where(upper < -1e-11, -1, 0))
    # If the observed box cannot contain a model point, abstain.
    valid = (lo <= hi).all(axis=1)
    for i in range(3):
        valid &= lo[:, i] <= hi[:, (i+1) % 3] + hi[:, (i+2) % 3] + 1e-13
    return np.where(valid, decision, 0), lower, upper, valid


def allocation(s, n, extra, policy):
    """Allocate a fresh batch. Decisions use past counts only."""
    if policy in ("uniform", "planned") or not n.any():
        if extra % 3:
            raise ValueError("Use a batch divisible by three")
        return np.full_like(n, extra // 3)
    if policy != "adaptive":
        raise ValueError("Unknown policy")
    q = np.clip((s+.5)/(n+1), 1e-6, .5-1e-6)
    # Local first-order approximation to the width of a box bound for
    # the empirically largest margin. Ties are deliberately broken X,Y,Z.
    axis = q.argmax(axis=1)
    r = np.arange(len(q))
    slope = np.repeat(2*(1 - q.sum(axis=1) + q[r,axis])[:,None], 3, axis=1)
    slope[r,axis] = 1 - 2*q[r,axis]
    w = (slope * np.sqrt(q*(1-q)))**(2/3)
    weights = .9 * w / w.sum(axis=1, keepdims=True) + .1/3
    target = weights * extra
    out = np.floor(target).astype(np.int64)
    order = np.argsort(-(target - out), axis=1, kind="stable")
    more = extra - out.sum(axis=1)
    for i in range(3):
        out[r, order[:,i]] += (more > i)
    return out


def study(case, policy, trials, seed):
    q = np.array(CASES[case])
    weights = pauli(q)
    assert np.all(weights >= 0) and weights.argmax() == 0
    true_score = 0. if case == "D" else float(score(q))
    truth = int(np.sign(true_score))
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(
        [seed, list(CASES).index(case), POLICIES.index(policy)])))
    s = np.zeros((trials, 3), dtype=np.int64)
    n = np.zeros_like(s)
    calls = np.zeros(trials, dtype=np.int8)
    cost = np.full(trials, LOOKS[-1], dtype=np.int64)
    base = dict(case=case, policy=policy, trials=trials, seed=seed)
    timeline, trace = [], []
    previous = 0
    for total in LOOKS:
        idx = np.flatnonzero(calls == 0)
        if idx.size:
            batch = allocation(s[idx], n[idx], total - previous, policy)
            n[idx] += batch
            s[idx] += rng.binomial(batch, q)
            assert np.all(n[idx].sum(axis=1) == total)
            call, lower, upper, valid = decide(s[idx], n[idx], policy)
            if total == LOOKS[0]:
                plug = plugin_positive(s, total // 3)
                n_plugin_positive = int(plug.sum())
                nonphysical = int((pauli(s/n).min(axis=1) < -1e-12).sum())
            if idx[0] == 0:
                trace.append(dict(**base, budget=total, counts="|".join(map(str,n[0])),
                                  errors="|".join(map(str,s[0])), lower=lower[0],
                                  upper=upper[0], valid=int(valid[0]), decision=int(call[0])))
            calls[idx] = call
            cost[idx[call != 0]] = total
        previous = total
        pos, neg = int((calls == 1).sum()), int((calls == -1).sum())
        wrong = int(((calls != 0) & (calls != truth)).sum())
        timeline.append(dict(**base, budget=total, positive=pos, negative=neg,
                             undecided=trials-pos-neg, wrong=wrong))
    row = dict(**base, qx=q[0], qy=q[1], qz=q[2], fidelity=weights[0],
               true_score=round(true_score,12), plugin_positive_at_3000=n_plugin_positive,
               plugin_nonphysical_at_3000=nonphysical, final_positive=pos,
               final_negative=neg, unresolved=trials-pos-neg, wrong=wrong,
               median_capped=float(np.median(cost)), mean_capped=cost.mean(),
               mcse_mean_capped=cost.std(ddof=1)/math.sqrt(trials))
    return row, timeline, trace


def export(directory, name, rows):
    with (directory / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=4096)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--out", type=Path, default=Path("replication"))
    args = parser.parse_args()
    if args.trials < 2 or args.seed < 0:
        parser.error("Use at least two trials and a non-negative seed.")
    args.out.mkdir(exist_ok=True, parents=True)
    summary, checkpoints, examples = [], [], []
    for case in CASES:
        for policy in POLICIES:
            row, timeline, trace = study(case, policy, args.trials, args.seed)
            summary.append(row)
            checkpoints.extend(timeline)
            examples.extend(trace)
            print(case, policy, "wrong", row["wrong"], "undecided", row["unresolved"],
                  "mean capped cost", round(row["mean_capped"]))
    export(args.out, "summary.csv", summary)
    export(args.out, "checkpoints.csv", checkpoints)
    export(args.out, "paths.csv", examples)


if __name__ == "__main__":
    main()
