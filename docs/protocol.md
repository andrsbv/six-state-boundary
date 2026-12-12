# Prospective comparison 01 · A bound for the margin

Question: on a fixed grid of equal sample counts, can bounding the linear part of the three margin polynomials reduce measurement cost at the same nominal error budget? This plan goes into the repository before generating results. It is an exploratory protocol, without third-party preregistration.

## Hold fixed

Use independent, stationary, trusted Bernoulli streams in X/Y/Z under the [Pauli model](geometry.md). All rules see the same cumulative counts at 11 looks, 1,000 × 2^k per axis, k = 0,…,10. Each method separately has a 1% simultaneous sign error budget per trajectory. Do not pick a winner after looking at a trajectory. This comparison is about statistical inference on calibration observations. No particular finite run is guaranteed to yield key.

- **Reference** — equal-tailed Clopper–Pearson intervals, two tails each at 0.01 / (6 × 11), propagated through the monotone box.
- **Control** — propagate a two-sided Hoeffding box at the same total budget.
- **Candidate** — expand each margin at the unknown true triple. Bound the three fixed linear projections and the coordinate errors with Hoeffding's inequality. Split the budget equally between these families. With r the resulting per-coordinate radius, the nonnegative quadratic remainder is at most 5r². Bound the gradient magnitude using the lower ends of the coordinate intervals. Use the maximum of the three lower and upper endpoints respectively.

All three return a strict sign only when the band clears zero by 1e-10. Abstain on an incompatible box. Stop at the first compatible strict sign, otherwise charge all 3,072,000 pairs. Record any incompatible checkpoints. Implementation, derivation and machine checks will follow in a separate commit.

## Fixed test grid

For each t in {0.30, 0.34, 0.40, 0.46} and each target margin d in {0, ±0.0025, ±0.006, ±0.012, ±0.030}, set

- s = 1 − sqrt(t(1 − t) + d)
- a = (t − s/2) / 2
- q = (s/2 − a, s/2 + a, t).

Each of these channels is physical, t is a largest error and the third margin equals d. Count equality as exact for the four d = 0 cases. Use 4,096 paired trajectories per triple, first with PCG64 seed 168237, then repeat with seed 954863. Use a distinct stream per triple keyed by its index in ascending t and ascending signed d. The second seed checks simulation stability within this model.

## Analysis

Primary comparison: ratio of mean capped cost on the **32 off-boundary triples**, weighted equally. Report savings as one minus the ratio of the candidate to reference means. Use a stratified paired delta-method Monte Carlo standard error, with an approximate two-sided 95% interval. Also report per-margin strata, error counts, unresolved counts and the Hoeffding control. Summarize the four boundary cases separately, since either strict call is an error there.

Retain the exploratory target from the earlier project plan. Call the cost target met only if the lower endpoint exceeds 10% in both runs, the candidate's unresolved share is at most one percentage point higher, and the same nominal risk argument holds. Report losses, abstentions and discrepancies even when the target is missed. This target does not imply a theorem on efficiency or a new security proof.

## Sources and overlap

The underlying six-state criterion is [Mishra and Senthilkumar, Corollary 1](https://arxiv.org/pdf/2612.06566#page=3). Concentration uses [Hoeffding (1963), Theorem 2](https://doi.org/10.1080/01621459.1963.10500830). There is prior work on [Bell-diagonal estimation](https://arxiv.org/abs/2503.11454), [anytime-valid state tomography](https://arxiv.org/abs/2601.20761) and [universal sequential quantum hypothesis testing](https://doi.org/10.1038/s41534-026-01420-x). The contribution evaluated here is a concrete sign bound and controlled experiment. This note makes no priority claim.
