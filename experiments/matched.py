"""Equal-budget comparison on shared, predeclared axis counts.

The two arms see prefixes of the same synthetic streams. Both can stop at
exactly the same totals, with the same alpha spending and confidence rule.
The scheduler cannot inspect the new batch before choosing its allocation.
"""
import argparse
from itertools import permutations
from pathlib import Path
import math

import numpy as np
from scipy.special import betaincinv

from study import LOOKS, RISK, export, pauli, score

# Distinct from pilot cases. All X,Y,Z permutations are included once.
FAMILIES = {
    "near-minus": (.268, .281, .289),
    "near-plus": (.251, .275, .305),
    "two-high": (.232, .321, .321),
    "two-low": (.252, .252, .326),
    "balanced": (.27, .27, .27),
    "noisy": (.288, .292, .299),
    "wide": (.206, .235, .352),
}
OPTIONS = np.array([(4, 4, 4), *permutations((3, 4, 5))], dtype=np.int64)
COUNTS = (4,)  # initial batch of 1,000 in each basis
N_LEVELS = 1 + 3 * (len(LOOKS) - 1)
TAIL = RISK / (2 * 3 * N_LEVELS)


def choose(s, n):
    """Minimize a local width proxy over seven allowed target vectors."""
    q = np.clip((s + .5) / (n + 1), 1e-6, .5 - 1e-6)
    axis = q.argmax(1)
    idx = np.arange(len(q))
    slope = np.repeat(2 * (1 - q.sum(1) + q[idx, axis])[:, None], 3, axis=1)
    slope[idx, axis] = 1 - 2 * q[idx, axis]
    a = slope * np.sqrt(q * (1 - q))
    cost = (a[:, None, :] / np.sqrt(OPTIONS)[None, :, :]).sum(2)
    return OPTIONS[cost.argmin(1)]


def decide_grid(s, n):
    lo = np.where(s == 0, 0., betaincinv(np.maximum(1, s), n - s + 1, TAIL))
    hi = np.where(s == n, 1., betaincinv(s + 1, np.maximum(1, n - s), 1 - TAIL))
    hi = np.minimum(.5, hi)
    possible = (lo <= hi).all(1)
    for i in range(3):
        possible &= lo[:, i] <= hi[:, i-1] + hi[:, i-2] + 1e-13
    verdict = np.where(score(hi) > 1e-11, 1, np.where(score(lo) < -1e-11, -1, 0))
    return np.where(possible, verdict, 0)


def compare(q, trials, rng, selector=choose):
    q = np.array(q)
    assert min(pauli(q)) >= 0 and max(q) <= .5
    truth = int(np.sign(score(q))) if abs(score(q)) > 1e-12 else 0
    # Latent grid is generated independently of both policies. Only reveal
    # the requested prefix. Once both stop, that replicate can be retired.
    shape = (trials, 3)
    latent = np.zeros(shape, dtype=np.int64)
    previous = 0
    costs = np.full((trials, 2), LOOKS[-1], dtype=np.int64)
    calls = np.zeros((trials, 2), dtype=np.int8)
    s, n = np.zeros_like(latent), np.zeros_like(latent)
    for j, budget in enumerate(LOOKS):
        alive = np.flatnonzero((calls == 0).any(1))
        if not alive.size:
            break
        u = budget // 12
        choices = np.full((alive.size, 3), 4) if not j else selector(s[alive], n[alive])
        levels = COUNTS if not j else (3, 4, 5)
        prefixes = []
        for multiple in levels:
            target = multiple * u
            assert target > previous
            latent[alive] += rng.binomial(target - previous, q, size=(alive.size, 3))
            prefixes.append(latent[alive].copy())
            previous = target
        for arm, schedule in enumerate((np.full_like(choices, 4), choices)):
            use = np.flatnonzero(calls[alive, arm] == 0)
            if not use.size:
                continue
            pos = alive[use]
            nx = schedule[use] * u
            assert np.all(nx.sum(axis=1) == budget)
            if j:
                sx = np.take_along_axis(np.stack(prefixes, 2)[use],
                                        (schedule[use] - 3)[:, :, None], 2)[:, :, 0]
            else:
                sx = prefixes[0][use]
            if arm == 1:
                assert np.all(nx > n[pos]) and np.all(sx >= s[pos])
                n[pos], s[pos] = nx, sx
            calls[pos, arm] = decide_grid(sx, nx)
            costs[pos[calls[pos, arm] != 0], arm] = budget
    wrong = (calls != 0) & (calls != truth)
    return costs, calls == 0, wrong


def summary(name, q, costs, unresolved, wrong):
    base, other = costs.T
    frac = 1 - other.mean() / base.mean()
    influence = ((1-frac)*base - other) / base.mean()
    se = influence.std(ddof=1) / math.sqrt(len(base))
    return dict(
        case=name, qx=q[0], qy=q[1], qz=q[2], n=len(base),
        mean_equal=round(base.mean(), 4), mean_adaptive=round(other.mean(), 4),
        saved_pct=round(100*frac, 5), mcse_pct=round(100*se, 5),
        unresolved_equal=int(unresolved[:, 0].sum()),
        unresolved_adaptive=int(unresolved[:, 1].sum()),
        wrong_equal=int(wrong[:, 0].sum()), wrong_adaptive=int(wrong[:, 1].sum()))


def run(trials, seed):
    rows, all_cost, all_unresolved, all_wrong = [], [], [], []
    for family, channel in FAMILIES.items():
        for i, q in enumerate(sorted(set(permutations(channel))), 1):
            rng = np.random.default_rng(np.random.SeedSequence([seed, len(rows)]))
            cost, unresolved, wrong = compare(q, trials, rng)
            rows.append(summary(f"{family}-{i}", q, cost, unresolved, wrong))
            all_cost.append(cost)
            all_unresolved.append(unresolved)
            all_wrong.append(wrong)
    # Equal weight per labelled triple. Monte Carlo SE stratified by triple.
    costs = np.stack(all_cost)
    aggregate = summary("all", ("", "", ""), costs.reshape(-1, 2),
                        np.vstack(all_unresolved), np.vstack(all_wrong))
    base, other = costs[:, :, 0], costs[:, :, 1]
    z = (base * (other.mean()/base.mean()) - other) / base.mean()
    se = np.sqrt(z.var(axis=1, ddof=1).sum() / trials) / len(rows)
    aggregate["mcse_pct"] = round(100 * se, 5)
    return rows + [aggregate]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=2048)
    parser.add_argument("--seed", type=int, default=794351)
    parser.add_argument("--out", type=Path, default=Path("replication"))
    args = parser.parse_args()
    if args.trials < 2 or args.seed < 0:
        parser.error("expected at least two trials and a nonnegative seed")
    rows = run(args.trials, args.seed)
    args.out.mkdir(exist_ok=True, parents=True)
    export(args.out, "matched.csv", rows)
    print(rows[-1])
