# A one-step change in the verdict, a two-count change in the mean

The two tables on either side of the [slider transition](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=xy&h=3921&k=1.05095) lead to different decisions. Can the measurement distinguish their two generating states in a new run?

**The best rule gets 50.0798% correct** with a million observations per setting and equal priors. Guessing gives 50%. The expected number of XY agreements changes from 507,842 to 507,844. Its standard deviation is about 500 under either state. The two-count difference explains why a sharp software threshold says so little about measurement resolution.

[Plan fixed at 75b8c91](https://github.com/andrsbv/six-state-boundary/blob/75b8c917972a7f73fdcf9144ad51496b76b8e6d2/docs/detection-plan.md) · [State construction](hidden-xy.md) · [Code](../experiments/detection.py) · [Tests](../experiments/test_detection.py) · [All tables](../experiments/detection-data)

## Which state generated the data?

Select A or B with equal probability once for the whole experiment. Measure $n$ independent copies at each of the nine Pauli settings, with aligned axes and equal response. Only XY has different probabilities. For $h_A=3921$ and $h_B=3922$, define $p_i=(1+h_i/250000)/2$. Both outcomes within either parity class are equally likely. The full likelihood ratio therefore depends only on the number $S$ of XY agreements, distributed as $\mathrm{Binomial}(n,p_i)$. This argument assumes the two alternatives are known and the sample size is fixed.

Choosing the larger of the two likelihoods maximizes the success probability separately for each possible observation. The log ratio for B over A increases with S. Choose B for $S\ge c$ with

$$
c=\left\lceil\frac{n\log[(1-p_A)/(1-p_B)]}
{\log[p_B/p_A]+\log[(1-p_A)/(1-p_B)]}\right\rceil,
\qquad
P_{\rm correct}=\tfrac12[P_A(S<c)+P_B(S\ge c)].
$$

At the primary exposure $c=507844$. The error is 49.8805% given A and 49.9599% given B. Neither K nor the control's error budget enters this calculation. The result falls inside the 55% near-chance region specified in the plan.

| Copies in XY | Copies across all settings | Best accuracy, 3921 vs 3922 | Best accuracy, 0 vs 5000 |
|---:|---:|---:|---:|
| 10,000 | 90,000 | 50.0080% | 84.1357% |
| 100,000 | 900,000 | 50.0252% | 99.9218% |
| 1,000,000 | 9,000,000 | 50.0798% | >99.9999% |
| 4,000,000 | 36,000,000 | 50.1596% | >99.9999% |

The [directional errors](../experiments/detection-data/classification.csv) retain small probabilities even where printed accuracy rounds to one. The widest pair serves as a positive control.

### A necessary exposure

Write $B=\sqrt{p_Ap_B}+\sqrt{(1-p_A)(1-p_B)}$. The affinity of the full data laws is $B^n$ by independence. For equal priors, summing the pointwise larger mass gives $(1+\mathrm{TV})/2$. Factor $|P-Q|=|\sqrt P-\sqrt Q|(\sqrt P+\sqrt Q)$ and use Cauchy–Schwarz to obtain $\mathrm{TV}\le\sqrt{1-B^{2n}}$. Thus 95% accuracy requires at least

$$
\left\lceil \frac{\log(1-0.9^2)}{2\log B}\right\rceil
=415080645729
$$

observations in XY for the adjacent pair. This lower bound need not suffice. It extrapolates the ideal IID model, far beyond the supported table size. The allocation here spends eight more copies at other settings for every XY copy. This calculation says nothing about the optimal allocation for a different scientific objective.

## How often does XY contradict the model?

This question concerns **one control**. It leaves out random variation in the matched projection and the other five controls. A flag means the conditional interval misses the allowed odds range $[1/K,K]$. The following rates cannot be interpreted as the probability of the final joint verdict.

**Fixed margins.** Condition on both XY zero-outcome totals equalling $n/2$. Then $X=n_{00}$ has mass proportional to $\binom{n/2}{x}^2\theta^x$ with $\theta=[p_i/(1-p_i)]^2$. Sum both excluded tails of this distribution using the [inclusive rule](crossbasis.md#conditional-intervals) at $0.01/(2m)$ per tail. With $n=1000000$, $K=1.05095$ and $m=9$, the accepted integers run from 246079 to 253921 inclusive.

| Generating law | Conditional probability of an XY flag |
|---|---:|
| Baseline, odds 1 | $1.88\times 10^{-55}$ |
| Null boundary, odds K | 0.05506% |
| A, h = 3921 | 49.9210% |
| B, h = 3922 | 50.0806% |
| Wider perturbation, h = 5000 | 99.9992% |

At K = 1 the same phenomenon occurs near the other step. The rates are 49.9204% at 815 and 50.0800% at 816. [All 112 rows](../experiments/detection-data/conditional.csv) include the two family sizes and exposures from 10000 to 4000000. The columns `log10_left`, `log10_right` and `log10_pass` preserve tiny excluded or accepted masses. `null_edge` sets the generating odds directly. With K = 1 it repeats the baseline by design.

**Random margins.** Draw whole XY tables from the specified multinomial law. Test each at its actual margins. This estimates a different probability from the preceding calculation.

| State | Flagged / drawn | Estimated rate | Monte Carlo standard error |
|---|---:|---:|---:|
| A | 2055 / 4096 | 50.17% | 0.78 percentage points |
| B | 2077 / 4096 | 50.71% | 0.78 percentage points |

The standard error is $\sqrt{\hat p(1-\hat p)/4096}$ per run. The uncertainty of the difference is about 1.10 percentage points, larger than the observed separation. The simulations have insufficient precision to rank A and B. [Seeds and outputs](../experiments/detection-data/random-margins.csv) follow the plan. They measure numerical sampling variation under the model. They contain no laboratory observations.

## Reproduce or change the pair

Use Python 3.12 in a clean checkout. The first study command verifies all 122 rows in memory without rewriting them. The second prints JSON for a custom pair and the null boundary, without simulation.

```sh
python -m pip install -r experiments/requirements.txt
python experiments/detection.py
python experiments/detection.py --pair 3921 3922 --events 1000000 --k 1.05095 --family 9
python -m unittest discover -s experiments -p 'test_detection.py' -v
```

Use two increasing integer state indices in 0–5000, even exposure 2–10000000 per setting, K in 1–100 and 9 or 18 slots. Empty tails have undefined logarithms and appear as `null` in JSON. Only `--write` replaces the published CSVs.

The likelihood threshold and affinity use 60-digit decimal arithmetic. Binomial tails are floating-point evaluations of finite sums. Separate checks compare rational enumeration on small supports and all 1,000,001 agreement counts at the primary exposure. For conditional probabilities the implementation sums log mass ratios from a mode. Tests use log factorials to recover the integer windows on the full grid. Sampled flags are checked against complete reports on the first three draws per state.

**Analysis record.** The exposures, comparisons, random seeds and outcomes follow the archived plan. During implementation we [corrected an inconsistency](crossbasis.md#numerical-checks) at unrounded compatibility endpoints in version 0.6.1. The independent full-support calculation agrees with all 16 planned windows. The study is retrospective and follows an already selected contrast. No finite-key inference or conclusion about a real source follows.
