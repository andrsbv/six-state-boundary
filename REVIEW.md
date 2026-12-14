# How to check the XY result

**Status · Open for scrutiny.** This is a guide to an internal reproducibility check. There has been no external peer review. A successful run cannot demonstrate novelty, validate the source model or certify a key.

The central question is whether a decision that changes when two counts move can resolve the corresponding *states*. The software finds a sharp transition on expected tables. The two states remain difficult to identify even under a more permissive measurement model.

## Start with one command

Use a fresh checkout and Python 3.10 or later. No network, package installation, private data or hardware is needed after checkout.

```sh
git clone https://github.com/andrsbv/six-state-boundary.git
cd six-state-boundary
git rev-parse HEAD
python scripts/review.py
```

Keep the commit ID and JSON together. The command exits with an error if the primary CSV changes the likelihood cutoff, the reported accuracy misses the arithmetic tolerance, or a bracket fails. It prints the local CSV digest for provenance. This checksum alone does not authenticate the source.

| Claim | Expected observation | What to challenge |
|---|---|---|
| Two physical states have the same matched data | At K = 1.05095, h = 3921 gives `positive` and h = 3922 gives `incompatible` | Trace the [two-qubit projectors](experiments/test_xy_study.py). A change outside XY or a negative eigenvalue would invalidate the example. |
| The full nine-setting likelihood has one sufficient count | Choose B from 507844 XY agreements onward. Accuracy lies in [0.500797982007, 0.500797982008]. | Derive the likelihood without reducing the observations first. Check both signs at the cutoff. A better equal-prior decision on the same measurement contradicts this claim. |
| One control flags roughly half the time near this step | Given both margins balanced, the rates are 0.49921036 and 0.50080633. | Recompute the inclusive tails at the allowed odds endpoints. A probability-ordered two-sided test answers a different question. Keep the [random-margin experiment](experiments/detection-data/random-margins.csv) separate. |
| Arbitrary joint measurements have limited headroom | At nine million IID copies, the optimum is above 50.269% and below 50.338%. | Verify the factor of two in trace distance, the **unsquared** fidelity convention and the total number of copies. Compare to a direct Helstrom calculation at small copy counts. |
| An entangled measurement within each pair can beat the adaptive separable ceiling | At 3881 vs 3962, the pair rule reaches 70.7669%, above a ceiling of 68.7496%. | Check the [conditional variance bound](docs/parity.md#one-pair-score), the [shifted Taylor remainder](docs/event-bound.md#proof) and the assumption of classical memory between pairs. |
| The same rule works through outcome-independent error bursts | With at most 25% expected ZZ flips, the fixed rule at 3881 vs 3962 reaches at least 69.0991%. | Check the [conditional score moments and convexity](docs/robust-parity.md). Make the flips outcome-dependent and reproduce the counterexample. |
| Private control protects against axis errors in the model | At 3° the controlled lower bound exceeds 69.4956%. At 11.606° the worst case reaches 50%. | Reconstruct [both extreme angle mixtures](docs/axis-drift.md#exact-reduction-to-a-simple-test). Check whether the device can react to the current coin and whether a trusted Y pulse is available. |
| Equal pulse fidelity can give opposite comparisons | At 3° analyzer drift, 0.004° rotation error preserves an advantage. A 0.002° phase budget can put the entire two-control family below XY. | Verify [the mixed schedules](docs/pulse.md#an-upper-bound-with-the-entire-control-record), the gate overlap and the independent convolution. Check which claims require separate worst cases. |

The quick command covers the two deterministic decisions, the likelihood ordering, both discrimination brackets, the two ideal pair comparisons, the error budget and counterexample, the axis study, both pulse comparisons and one published classification row. The matrix, window and simulation checks require the research tests below.

### Why the quick check is different

[The main study](experiments/detection.py) evaluates binomial tails with SciPy. [The review script](scripts/review.py) uses integers and fractions. For state h, let $y=250000+h$, $z=250000-h$. Start at a mode $\lfloor(n+1)y/(y+z)\rfloor$ with weight $10^{32}$. To move from $s-1$ to $s$ multiply by $(n-s+1)y/(sz)$. To move from $s+1$ to $s$ multiply by $(s+1)z/[(n-s)y]$.

Propagate integer weights rounding both down and up. Once the lower weight becomes zero, all remaining masses on that side are bounded by the current upper weight because the ratios decrease. Add that weight times the remaining number of terms to the upper total. For any event, use the lower numerator over the upper total, and the upper numerator including the omitted mass over the lower total. This encloses the normalized probability without relying on a normal approximation. Comparing enclosures for the two point probabilities on either side of the proposed cutoff settles the ordering by monotonicity. The [quantum upper bound](experiments/quantum_limit.py) has a separate [rounding argument](docs/resolution.md#derivation-and-rounding).

### Reproduce the numerical work

In a clean Python 3.12 environment from the repository root, run

```sh
python -m pip install --only-binary=:all: -r experiments/requirements.txt
python -m unittest discover -s tests -p 'test_review.py' -v
python experiments/pulse.py --check
python experiments/pulse.py --matched
python experiments/pulse.py --witnesses
python -m unittest discover -s tests -p 'test_pulse.py' -v
python -m unittest discover -s experiments -p 'test_pulse_study.py' -v
python experiments/axis_drift.py --check
python -m unittest discover -s tests -p 'test_axis_drift.py' -v
python -m unittest discover -s experiments -p 'test_axis_study.py' -v
python experiments/robust_parity.py --check
python -m unittest discover -s tests -p 'test_robust_parity.py' -v
python -m unittest discover -s experiments -p 'test_robust_study.py' -v
python -m unittest discover -s experiments -p 'test_xy_study.py' -v
python -m unittest discover -s experiments -p 'test_detection.py' -v
python -m unittest discover -s experiments -p 'test_quantum_limit.py' -v
python experiments/parity.py --check
python -m unittest discover -s tests -p 'test_parity.py' -v
python -m unittest discover -s experiments -p 'test_parity_study.py' -v
```

The detection tests recompute all 122 rows, including 8192 multinomial draws. Counts and cutoffs must agree exactly. The numerical CSV comparator uses relative tolerance $10^{-9}$ with an absolute allowance of $10^{-12}$ only on log probabilities. The primary accuracy is checked separately to absolute tolerance $10^{-10}$. The [complete suite](README.md#reproduce-and-contribute) also exercises the sequential studies, published tables and browser math.

## Scope of the contribution

- [Kaufmann, Quadeer and Elkouss, Phys. Rev. A 112, 042434 (2025)](https://doi.org/10.1103/5f1m-p865) study estimation **within** the Bell-diagonal family. The observation after [Eq. 30 of the manuscript](https://arxiv.org/pdf/2503.11454v3#page=9) motivates checking what happens when a known perturbation leaves that family. This project does not establish an improvement over their estimators.
- The asymptotic sign interpretation relies on a [recent preprint](https://arxiv.org/abs/2612.06566). The state-discrimination calculations depend on the two matrices and the measurement model alone. A revision to the key-distillation theorem would require reassessing the interpretation of the sign.
- [The planned study](https://github.com/andrsbv/six-state-boundary/blob/75b8c917972a7f73fdcf9144ad51496b76b8e6d2/docs/detection-plan.md) used a previously observed transition. [The collective bound](docs/resolution.md#would-a-different-measurement-help) and integer replay came later. All three use established methods. No priority claim or independent validation is implied.
- [The two public count tables](docs/basis-plan.md) test the use of controls on other data. Neither reproduces these two synthetic states. The first separate empirical check would need a specified preparation, independent gain calibration and a sampling protocol fixed before inspecting outcomes.

## Report a discrepancy

[Open a scientific check](https://github.com/andrsbv/six-state-boundary/issues/new?template=scientific-check.yml) with the exact claim, revision, assumptions, method and result. An independently derived counterexample is useful even without code. Separate a calculation error from a changed model. Share only synthetic or already public aggregates. Never post private experimental records, raw key material or credentials.

The questions above follow the emphasis on correctness, significance, limitations and reproducibility in [Quantum's referee guidance](https://quantum-journal.org/instructions/referees/) and [JOSS's software review criteria](https://joss.readthedocs.io/en/latest/review_criteria.html). This checklist has no connection with an editorial decision.
