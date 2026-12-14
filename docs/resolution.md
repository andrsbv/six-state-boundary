# A one-step change in the verdict, a two-count change in the mean

The two tables on either side of the [slider transition](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=xy&h=3921&k=1.05095) lead to different decisions. Can the measurement distinguish their two generating states in a new run?

**The best rule gets 50.0798% correct** with a million observations per setting and equal priors. Guessing gives 50%. The expected number of XY agreements changes from 507,842 to 507,844. Its standard deviation is about 500 under either state. The two-count difference explains why a sharp software threshold says so little about measurement resolution.

[Plan fixed at 75b8c91](https://github.com/andrsbv/six-state-boundary/blob/75b8c917972a7f73fdcf9144ad51496b76b8e6d2/docs/detection-plan.md) · [State construction](hidden-xy.md) · [Code](../experiments/detection.py) · [Tests](../experiments/test_detection.py) · [All tables](../experiments/detection-data)

[Open the two distributions](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=xy&h=3921&k=1.05095#resolution) and change the number of copies per setting. The graph draws both binomial laws on one vertical scale, using a window extending four standard deviations beyond the two means. The marker gives the probability of the more likely state conditional on that one count and equal priors. The accuracy above it averages over every possible count, including those beyond the plot. The browser computes the tails by adjacent mass ratios and checks against the [published comparisons](../tests/test_browser_crosscheck.py) in the test suite.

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

## Would a different measurement help?

**Exploratory extension, added after the planned study.** Keep the two equally likely states and the same total budget of $M=9000000$ independent two-qubit copies. Allow a single joint measurement on all copies, with no extra side information. Under these assumptions the optimal success probability is bracketed by

$$
50.239\% < P_{\rm optimal} < 50.338\%.
$$

The lower side is attainable by using all copies for XY and applying the previous rule at $n=M$ (50.239393% correct to the digits shown). This strategy sacrifices the other settings. It cannot simultaneously perform the nine-setting diagnostic. The upper side comes from a fidelity inequality and need not be tight. We do not know the exact collective optimum.

**Later improvement.** A [joint measurement within each pair](parity.md) now improves the attainable lower endpoint to 50.2692045314% for the same alternatives and budget. The previous interval records what the all-XY comparison alone established. The unrestricted upper bound is unchanged.

### Derivation and rounding

Use **root fidelity** $F=\|\sqrt{\rho_A}\sqrt{\rho_B}\|_1$. For direct sums in the same block decomposition, the trace norms add. For a pair of positive two-dimensional blocks $R,S$, the two singular values of $\sqrt R\sqrt S$ give

$$
F(R,S)^2=\operatorname{Tr}(RS)+2\sqrt{\det R\det S}.
$$

Reorder the computational basis into $(00,11)$ and $(01,10)$. In units of $1/1000000$, the two diagonal entries within each block are both $u$, and the upper off-diagonal entry is $v\mp ih$. Use $(u,v)=(365000,230000)$ in the even block and $(135000,0)$ in the odd block. The sign of the imaginary part reverses in the odd block. Set $d_h=u^2-v^2-h^2$. Summing the two block contributions for $a=3921,b=3922$ gives

$$
F=\frac{1}{1000000}\sum_{(u,v)}
\sqrt{2\left(u^2+v^2+ab+\sqrt{d_a d_b}\right)}
\approx0.99999999999746152.
$$

For equal priors, Holevo–Helstrom gives $(1+T)/2$ where $T$ is half the trace norm of the difference of the two product states. Root fidelity multiplies over copies. Fuchs–van de Graaf then gives $T\le\sqrt{1-F^{2M}}$. See [Watrous, *The Theory of Quantum Information*, Theorem 3.4, Proposition 3.16 and Theorem 3.33](https://johnwatrous.com/wp-content/uploads/TQI.pdf). These are standard inequalities. The calculation applies them to the specified pair.

Since subtracting a rounded fidelity from one is delicate, [the bound](../experiments/quantum_limit.py) uses integer arithmetic at scale $10^{30}$. Round each inner and outer square root down, then round each multiplication down during exponentiation by squaring. This lower bound on $F^{2M}$ increases the resulting upper bound on T. Round the final square root up. The resulting rational ceiling for success is

$$
\frac{201351910760379884986601168363}{400000000000000000000000000000}
<0.50338.
$$

[Tests](../experiments/test_quantum_limit.py) also evaluate full complex matrices with singular values, compute the optimal success directly for one through three copies, and compare the many-copy ceiling to a separate 75-digit calculation. The integer upper bound uses only the Python standard library.

```sh
python experiments/quantum_limit.py
python -m unittest discover -s experiments -p 'test_quantum_limit.py' -v
```

## Reproduce or change the pair

For a separate arithmetic check, run `python scripts/review.py` with Python 3.10+ and no installed dependencies. Its [integer calculation](../REVIEW.md#why-the-quick-check-is-different) brackets the optimum more tightly than the rounded CSV. At the primary exposure the SciPy and integer calculations differ by less than $2\times10^{-14}$ in absolute probability on the development machine.

Use Python 3.12 in a clean checkout. The first study command verifies all 122 rows in memory without rewriting them. The second prints JSON for a custom pair and the null boundary, without simulation. The third replays the probability at the selected count in the plot.

```sh
python -m pip install -r experiments/requirements.txt
python experiments/detection.py
python experiments/detection.py --pair 3921 3922 --events 1000000 --k 1.05095 --family 9
python experiments/detection.py --pair 3921 3922 --events 1000000 --agreements 507844
python -m unittest discover -s experiments -p 'test_detection.py' -v
```

Use two increasing integer state indices in 0–5000, even exposure 2–10000000 per setting, K in 1–100 and 9 or 18 slots. Empty tails have undefined logarithms and appear as `null` in JSON. Only `--write` replaces the published CSVs.

With `--agreements S` the tool reports the decision, natural log likelihood ratio and two posterior probabilities at the chosen count. It uses $P(B\mid S)=1/(1+\exp(-\ell))$, with $\ell=S\log(p_B/p_A)+(n-S)\log[(1-p_B)/(1-p_A)]$. At 507844 agreements the probability for B is about 50.0002%. This differs from the average accuracy of 50.0798%. The log ratio remains usable at extreme counts where a posterior rounds to zero or one. Point replay permits odd exposures, omits the balanced-margin analysis and takes neither `--k` nor `--family`.

The likelihood threshold and affinity use 60-digit decimal arithmetic. Binomial tails are floating-point evaluations of finite sums. Separate checks compare rational enumeration on small supports and all 1,000,001 agreement counts at the primary exposure. For conditional probabilities the implementation sums log mass ratios from a mode. Tests use log factorials to recover the integer windows on the full grid. Sampled flags are checked against complete reports on the first three draws per state.

**Analysis record.** The exposures, comparisons, random seeds and outcomes follow the archived plan. During implementation we [corrected an inconsistency](crossbasis.md#numerical-checks) at unrounded compatibility endpoints in version 0.6.1. The independent full-support calculation agrees with all 16 planned windows. The study is retrospective and follows an already selected contrast. No finite-key inference or conclusion about a real source follows.
