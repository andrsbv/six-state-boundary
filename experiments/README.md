# Six-state boundary · a reproducible research pilot

**Can calibration data settle the sign of a six-state distillation criterion before a measurement budget runs out?** This is an exploratory experiment on synthetic Pauli channels. It generates no secret keys, uses no hardware and gives no finite-key security guarantee. The mathematical criterion comes from a recent preprint. Check its assumptions and current version before building on it.

For the XY discrimination study use [the sampling note](../docs/resolution.md) and [the review guide](../REVIEW.md). Run `python detection.py` here to check all 122 rows in `detection-data/`.

## Reproduce from this directory

Run these commands from the experiments directory with Python 3.12. The browser and core CLI do not require these packages.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
```

## Reproduce both runs

```sh
python study.py --out first
python exact_baseline.py > first/exact.csv
python lower_bound.py > first/lower_bound.csv
python study.py --seed 8459317 --out second
```

Compare the generated tables to their namesakes in `pilot-data` and `validation-data`. The other tables are from the [matched](../docs/matched.md) and [projected](../docs/projection.md) studies. Run `python scripts/reproduce.py` from the repository root to verify the sixteen pilot and validation tables. Random streams use NumPy PCG64 keyed by seed, case index and policy index. Different policies use independent streams. Vectorization removes stopped paths and affects the stream as batch sizes change. Exact binary reproducibility can depend on library versions and platform. The second run changes the seed, keeping the model and cases fixed. It is a replication check, not external validation.

- `summary.csv` contains 15 rows, one per case and policy. The first-look plug-in columns count raw positive signs and physically inconsistent reconstructions. The final columns give controlled calls, wrong signs, unresolved paths, median/mean capped cost and Monte Carlo standard error of the capped mean.
- `checkpoints.csv` holds cumulative decisions and abstentions at every scheduled total.
- `paths.csv` records the first trajectory of each combination until stopping. Fields separated by a vertical bar follow X, Y, Z order.
- `exact.csv` checks only the unprotected first-look calculation using a separate summation algorithm.
- `test_study.py` checks the paper-to-code mapping, physical examples, symmetry, ordering, monotonicity, exact small-count comparisons, stopping logic, endpoints, invalid inputs and replay.

## Model and decision target

We simulate independent, identically distributed copies of a stationary Bell-diagonal state. Each copy contributes one error indicator in a matched Pauli basis after consistent outcome relabeling, including the Y basis. Measurements are trusted. Model the three streams as independent Bernoulli sequences with probabilities `q = (qx, qy, qz)`. These are calibration observations. A matched pair is neither a transmitted optical pulse nor a secret bit. The simulator does not model sifting, key generation, detector flaws, correlated attacks or authentication.

Write `h = (qx + qy + qz)/2` and `(pI,px,py,pz) = (1-h,h-qx,h-qy,h-qz)`. The weights must be nonnegative. On the half cube `[0,1/2]^3`, `pI` is a largest weight since `pI - pi = 1 - qj - qk`. The reference Bell overlap is `pI`. In Corollary 1, Eq. (5) of [Mishra and Senthilkumar](https://arxiv.org/pdf/2612.06566#page=3), substitute `pI + pi = 1 - qi` for each permutation of X, Y, Z.

```text
Di(q) = (1 - qj - qk)^2 - qi(1 - qi)
D(q)  = max(Dx, Dy, Dz)
```

Conditional on that paper's model, `D > 0` marks the possibility of a positive asymptotic classical secret-key rate after six-state measurements. `D <= 0` is the other side including equality. D is a dimensionless margin, not a rate. The statistical rule only declares a **strict** side. At known equality (case D) either strict declaration counts as wrong.

For cases A and B the weights are (0.58, 0.14, 0.14, 0.14) and (0.58, 0.19, 0.14, 0.09). Both mean errors equal 28%. The scores are −0.008 and +0.019. Along (0.28−d, 0.28, 0.28+d), for 0 ≤ d ≤ 0.08, the score is −0.008 + 0.44d + 2d². The sign changes without changing the mean. The familiar symmetric threshold (5−√5)/10 describes equal components.

Two useful identities explain the code. `Di - Dj = (qi - qj)(1 - 2qk)`, so the largest observed component maximizes the margin on the half cube. Every partial derivative of Di is nonpositive there. Thus a simultaneous rectangular confidence region [L,U] implies `D(U) <= D(q) <= D(L)`. The corners need not themselves be physical. They enlarge the optimization domain conservatively. If the box has empty intersection with the model, the routine abstains. Signs within 1e−11 of zero are left undecided. Numerical calculations use float64, without certified interval arithmetic.

## Three ways to inspect the evidence

The 11 total budgets are `3000 * 2^k` for k = 0 through 10. All policies start at 1,000 observations per basis. Each simulation stops on its first strict sign. Unresolved trajectories are charged the full 3,072,000-pair budget.

1. **Uniform.** Equal allocation. For s errors out of n trials in one basis, invert the Jeffreys mixture likelihood ratio `M(p) = B(s+1/2,n-s+1/2) / [π p^s (1-p)^(n-s)]` at threshold `3/0.01`. B is the beta function. Under a fixed true p the mixture is a nonnegative martingale, or a supermartingale at endpoints. Ville's inequality and a union bound over three streams yield at least 99% simultaneous coverage for a single trajectory under the model. Each inversion uses 42 bisections with exterior brackets.
2. **Adaptive.** The same confidence sequence. For the next batch, take the absolute gradient of the current leading margin, multiply each component by the estimated Bernoulli standard deviation, and raise to 2/3. Normalize and mix in 10% uniform exploration. This approximates minimizing a local sum of terms proportional to 1/√n. The rule uses smoothed past frequencies, breaks ties in X,Y,Z order and rounds by largest remainders. It does not claim optimality. The reveal schedule depends only on the past, so the same streamwise coverage argument applies.
3. **Planned.** Equal fixed counts per basis at each look. Use two-sided Clopper–Pearson intervals with tail probability `0.01/(2*3*11)`. A union bound covers exactly this preset grid. Arbitrary extra looks and data-dependent per-basis counts are not covered by this implementation.

Coverage is per trajectory, not over all simulations. Neither a sign-error bound nor zero observed mistakes is a composable QKD security parameter. The comparison of uniform and adaptive isolates the sampling policy here. The planned arm also changes the confidence construction and its allowed use. It was added after initial exploration. This pilot was not preregistered.

## A check independent of Monte Carlo

At the first look the naive rule plugs raw frequencies into D without guarding against estimation error. For a largest count m and other counts a,b, all at most n/2, positivity is equivalent to `a+b <= n-1-isqrt(m*(n-m))`. Sum the three independent binomial probabilities partitioned by **first** maximum. The resulting mass is a lower bound up to floating-point error. Summing the three omitted upper tails bounds the truncation error. It does not bound floating-point roundoff. Small cases are checked against enumeration. For case A the mass is 0.451867707680 versus 1,852/4,096 in the first uniform stream. This concerns a synthetic decision rule, not a QKD system's failure rate.

## Main results

Each entry below is the mean number of matched observations charged per trajectory, rounded to the nearest pair. There were 4,096 trajectories per cell and seed.

| Case | Errors in % | D | Uniform | Adaptive | Planned |
|---|---|---:|---:|---:|---:|
| A | 28,28,28 | −0.008 | 1,746,563 | 1,702,781 | 980,414 |
| B | 23,28,33 | +0.019 | 284,109 | 267,938 | 160,752 |
| C | 25,28,31 | +0.007 | 2,282,250 | 2,178,469 | 1,189,172 |
| D | symmetric boundary | 0 | 3,072,000 | 3,072,000 | 3,072,000 |
| E | 22,22,22 | +0.142 | 4,698 | 4,659 | 3,427 |

At the cap, the first run left two uniform C trajectories and all boundary trajectories undecided. No other path in that run was unresolved. All controlled decisions in both runs had the correct strict sign in this limited experiment. On B, adaptive sampling saved 5.69% in mean cost relative to uniform, while the median was 192,000 for both. The second seed gave about 5.74% mean savings. Do not generalize to arbitrary channels.

## A conditional information lower bound

Consider any almost surely finite, nonanticipating procedure on these Bernoulli streams. Fix a channel q off the boundary. Let F be the event that the method declares q's strict side by its cap. Suppose Pq(F) ≥ 0.95 and Pr(F) ≤ 0.01 for a physical channel r on the opposite side. This is a design target with an explicit power requirement. Coverage alone does not imply that power. A rule that always abstains fails it.

[Lemma 1 of Kaufmann, Cappé and Garivier, JMLR 2016](https://jmlr.org/papers/volume17/kaufman16a/kaufman16a.pdf#page=7) applied to the stopped draws gives the following bound. Let kl be binary relative entropy in nats, Ni the number of observations in basis i, and T their sum.

```text
kl(0.95,0.01) ≤ kl(Pq(F),Pr(F)) ≤ Σi Eq[Ni] kl(qi,ri)
              ≤ Eq[T] max_i kl(qi,ri).
```

For B, r = (0.238059, 0.288582, 0.338973) has negative margin. The largest per-observation divergence is about 0.0001804523 nats. Thus Eq[T] ≥ 23,146.83 pairs under those requirements. This is a lower bound on a mean, not an attainable budget or a guarantee for any run. The planned mean of 160,752 is about 6.9 times this reference. The gap could reflect a loose bound, a conservative procedure or both. No optimality claim follows.

`lower_bound.py` verifies four explicit alternatives on opposite sides and evaluates this bound using 55-digit decimal arithmetic. Feasible alternatives alone suffice. The code does not prove the alternatives optimal. The boundary case has no correct strict sign and is excluded. The benchmark applies to this local measurement model, not to arbitrary joint quantum measurements.

## Matched follow-up

The [follow-up experiment](../docs/matched.md) controls the allowed checkpoints and interval construction. It has separate seeds, new channels and common random streams. Its aggregate is not directly comparable to the pilot percentage for B.

## Related work

- [Bae and Acín, earlier two-way protocols](https://arxiv.org/abs/quant-ph/0610048) and [Murta et al., asymmetric noise](https://doi.org/10.1103/PhysRevA.101.062321).
- [Kaufmann, Quadeer and Elkouss, estimating Bell-diagonal states](https://arxiv.org/abs/2503.11454).
- [Sun, Bhatti and Elkouss, bound secrecy, v2](https://arxiv.org/abs/2611.37185v2), [Mishra and Senthilkumar, Pauli-channel criterion](https://arxiv.org/abs/2612.06566) and [Shi et al., error thresholds](https://arxiv.org/abs/2612.15380). Recent preprints as of 11 December 2026.
- [Howard et al., time-uniform confidence sequences](https://arxiv.org/abs/1810.08240) and [E. Kaufmann and Koolen, adaptive sampling](https://jmlr.org/papers/v22/18-798.html).
- [Cumitini et al., anytime-valid tomography](https://arxiv.org/abs/2601.20761) and [Morelli et al., sequential parameter testing](https://arxiv.org/abs/2608.01248). These are important prior work for any originality claim.

This exploratory study is intended for replication and critique. It makes no claim to priority or peer review.
