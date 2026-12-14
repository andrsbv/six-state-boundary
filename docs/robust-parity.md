# When 25% noise is easier than 19%

The [quota rule](parity.md) needs the ZZ error probability to set weights and quotas. Here is a second rule for the same joint measurement. It uses **every pair**, needs only four aggregate counts and allows the recording errors to arrive in bursts. Its one noise parameter is an upper bound on the expected fraction of flipped labels.

At nine million pairs, indices 3881 and 3962 and equal priors, two readout models give very different conclusions.

| ZZ readout model | Expected fraction flipped | Correct identification by the fixed rule |
|---|---:|---:|
| Arbitrary pattern independent of the ideal outcomes | ≤ 25% | ≥ 69.0991% |
| Flip half of one particular joint outcome | ≤ 18.4481% | ≤ 50.0012% |

The [adaptive separable ceiling](event-bound.md) for these two alternatives is **68.7496%**, rounded upward. Thus a single fixed joint rule clears the ideal comparator by more than **0.3496 percentage points** throughout the first model. The second row deliberately violates its independence assumption. It bounds the performance of this rule only.

[Try the fixed rule](https://andrsbv.github.io/six-state-boundary/parity.html#bursts) · [Probar en español](https://andrsbv.github.io/six-state-boundary/parity.html?lang=es#bursts) · [18 comparisons](../experiments/robust-parity.csv) · [Rational computation](../experiments/robust_parity.py) · [Matrix and Fourier checks](../experiments/test_robust_study.py) · [Exact tests](../tests/test_robust_parity.py)

This extension was developed after examining the [earlier grid](https://github.com/andrsbv/six-state-boundary/blob/9155fe3399f1cc52d8afdd75b519f2b6eb23fa67/experiments/parity.csv). Four of the 18 bounds are inconclusive, including every one-step comparison. No hardware data or secret key enters the calculation.

For a physically different error source, see the [joint analyzer with an unknown rotation](axis-drift.md). That model requires ideal ZZ readout.

## One decision for every pattern

Use the [two-qubit family and joint projectors](parity.md#2-an-attainable-procedure). For each independent pair let $Z_i$ and $X_i$ denote the ideal ZZ and XY **signs**, respectively. Conditional on one source parameter $e=h/250000$ for the entire run, their joint law is

$$
P_e(Z_i=z,X_i=x)=\tfrac14(1+tz+ex),\qquad t=0.46.
$$

Let $F_i\in\{-1,1\}$ be a sign multiplier and $L_i=F_i Z_i$ the recorded ZZ sign. For **each** hypothesis assume that the entire vector of multipliers is independent of the entire ideal record, and that

$$
R=\frac{1}{N}\sum_i \mathbf{1}\{F_i=-1\},\qquad \mathbb E_e R\le 1/4.
$$

There is no independence assumption between multipliers. The condition permits flipping the entire record on one run in four. A marginal error rate alone cannot establish the required independence. XY remains ideal.

Set $\beta=0.23$ and $Y_i=X_i(1-\beta L_i)$. Choose B if the average of the $Y_i$ is at least $m=(e_A+e_B)/2$. If $n_{zx}$ counts the recorded ZZ and XY signs, the equivalent integer decision is

$$
77(n_{++}-n_{+-})+123(n_{-+}-n_{--}) \ \ge\ \lceil100Nm\rceil .
$$

All four counts must sum to $N$. The rule is fixed before measuring. Its weights minimize the worst mean conditional variance among scores of this form under the stated error budget, since $1+\beta^2-2\beta t(1-2/4)$ is minimized at $\beta=t/2$. This variance calculation makes no optimality claim for classification.

## A finite-sample lower bound

Write $d=\sqrt{N}(e_B-e_A)/2$ and let $\Phi$ be the standard normal CDF. For the index pairs in this study and $1000\le N\le10^7$, the success probability **under either source** is at least

$$
\Phi\left(\frac{d}{\sqrt{1-\beta^2}}\right)-\frac{0.762}{\sqrt N}.
$$

**1. Condition on the entire error pattern.** Independence preserves the ideal product law. Since $\mathbb E X_i=e$, $\mathbb E Z_i=t$ and $\mathbb E X_iZ_i=0$, each conditional mean is exactly $e$. The mean conditional variance is

$$
v_e(R)=\frac{1}{N}\sum_i\operatorname{Var}(Y_i\mid F)
=1+\beta^2-2\beta t(1-2R)-e^2.
$$

The location of the errors drops out. For all patterns, including all labels flipped, $v_e(R)\ge 0.917^2$ and $|Y_i-e|\le1.247$, using $e\le4042/250000$.

**2. Compare each conditional sum with a normal variable.** Apply the independent, possibly non-identical Berry–Esseen inequality with constant 0.56 to the centered scores. See [Shevtsova, 2010, Theorem 1](https://doi.org/10.1134/S1064562410060062) and the [statement by Wilensky, Brown and Hazelton, p. 3](https://doi.org/10.1093/mnras/stad863). The uniform CDF error is bounded by

$$
0.56\,\frac{\sum_i\mathbb E[|Y_i-e|^3\mid F]}{(Nv_e(R))^{3/2}}
\le \frac{0.56\cdot1.247}{\sqrt{Nv_e(R)}}
\le \frac{0.762}{\sqrt N}.
$$

The middle inequality uses $|Y_i-e|^3\le1.247(Y_i-e)^2$. The same error bound holds at left limits by continuity of the Gaussian CDF. Hence the strict inequality defining success under A and the weak inequality under B are both covered. Each conditional success is at least $\Phi(d/\sqrt{v_e(R)})-0.762/\sqrt N$.

**3. Average over arbitrary bursts.** For $f(v)=\Phi(d/\sqrt{v})$ and standard normal density $\phi$,

$$
f'(v)=-\frac{d\phi(d/\sqrt v)}{2v^{3/2}},\qquad
f''(v)=\frac{d\phi(d/\sqrt v)}{4v^{5/2}}\left(3-\frac{d^2}{v}\right).
$$

The code verifies $d^2\le3v_e(0)$ before applying convexity. By Jensen's inequality and monotonicity,

$$
\mathbb E_e f(v_e(R))\ \ge\ f(\mathbb E_e v_e(R))
\ \ge\ f(1-\beta^2),
$$

since $\mathbb E_e v_e(R)\le1+\beta^2-\beta t-e^2\le1-\beta^2$. The error term is uniform in the pattern. This proves the bound even when a particular run exceeds the expected budget. There is no guarantee conditional on a specific over-budget run.

**Numerical direction.** For $z=d/\sqrt{1-\beta^2}$, round $z$ and $\sqrt N$ down at 12 decimal places with integer square roots. The first rounding decreases the Gaussian term and the second increases the penalty. Integrate the degree-13 Taylor polynomial for $\exp(-u)$ at $u=x^2/2$ from $x=0$ to the rounded $z$. The omitted remainder is nonnegative. Multiply the nonnegative lower integral by $0.39894<\phi(0)$, using $\pi<355/113$, and add $1/2$. All subsequent operations are rational. The CSV rounds the success floor down and the comparator ceiling up.

## A failure at a smaller error rate

Suppose each ideal $(Z_i,X_i)=(+1,+1)$ has its ZZ sign flipped with probability $1/2$, using a fresh coin. All other results are kept. The flip probability $p_e=(1+t+e)/8$ stays below 19%. Each flipped outcome raises the score by $2\beta$, so that $\mathbb E_e Y_i=e+2\beta p_e$. Even under A this exceeds the decision threshold by $s=2\beta p_{e_A}-(e_B-e_A)/2>0$.

The scores in this example are independent across pairs. Under A a correct decision needs a deviation from the mean of at least $s$. The average has variance at most $(1+\beta)^2/N$. Markov's inequality on the squared deviation, followed by a trivial success upper bound of one under B, gives

$$
P_{\rm correct}\le \tfrac12\left(1+\min\left\{1,\frac{(1+\beta)^2}{Ns^2}\right\}\right).
$$

The mechanism is the same under both sources. An experimenter who knows this readout law could design a different decoder. The example shows why a bound on the flip fraction **alone** cannot justify the fixed rule.

## Numerical cross-check

Rebuild the probabilities from the complex projectors, then convolve the distribution of $U_i=(123+100Y_i)/2$, supported on 0, 23, 100 and 123. For nine million pairs at gap 81, the [independent calculation](../experiments/test_robust_study.py) gives these approximate averages.

| Error process | Correct identification |
|---|---:|
| No flips | 70.1922% |
| Independent flips with probability 1/4 | 69.1270% |
| One contiguous block covering 1/4 of the run | 69.1270% |
| Entire record flipped with probability 1/4 | 69.3245% |
| Entire record always flipped, outside the budget | 66.7214% |

The two middle values agree at the displayed precision. The Fourier calculation uses a window of four million consecutive integers centered on the expected sum. For each independent convolution, Hoeffding's bound $2\exp(-2r^2/(123^2 N))$ checks the probability outside a radius $r=1999999$. The script requires this to be below $10^{-14}$. This controls aliasing only. The Fourier values involve floating-point rounding and play no role in the lower bound. For the whole-run mixture, combine the two conditional probabilities after convolution.

## Reproduce

From the repository root with Python 3.10 or newer, run

```sh
python experiments/robust_parity.py --check
python experiments/robust_parity.py --copies 9000000 --gap 81 --counts 2802794 2732207 1767793 1697206
python -m unittest discover -s tests -p 'test_robust_parity.py' -v
```

The example lands **exactly** on the threshold 14117400 and selects B. Move one observation from the third cell to the fourth and the score drops to 14117154, selecting A. These are synthetic counts. The command cannot infer independence from the table.

For the numerical cross-check, install the [research packages](../experiments/requirements.txt) in Python 3.12 and run

```sh
python experiments/test_robust_study.py
python -m unittest discover -s experiments -p 'test_robust_study.py' -v
```
