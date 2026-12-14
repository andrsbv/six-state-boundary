# A sharper ceiling from the final decision

[Explore both bounds](https://andrsbv.github.io/six-state-boundary/parity.html?flip=25) · [Comparar en español](https://andrsbv.github.io/six-state-boundary/parity.html?flip=25&lang=es)

An adaptive observer can choose a different separable measurement for every pair, conditional on earlier results. How well can the observer identify the source? The [first bound](parity.md#3-an-upper-bound-for-adaptive-separable-measurements) integrates the absolute score of the whole record. A tighter argument tracks the probability of just one event, **choosing source B**.

This extension was developed after inspecting the [first 72 comparisons](https://github.com/andrsbv/six-state-boundary/blob/c231eeaf40d3967d2e20453c74d12f337824e891/experiments/parity.csv). It preserves the hypotheses, measurements, quotas and original table. Only the comparator bound changes. This is a theoretical derivation for a specified model, open to correction.

## What changed

For 9 million pairs, two equally likely alternatives at indices 3881 and 3962, and a perfect ZZ label, the joint strategy succeeds with probability between 0.707669321472 and 0.707669321473. The new adaptive ceiling is 0.687495321753. This puts the attainable strategy more than **2.017 percentage points** above the entire comparator class. The numerical ceiling need not be attainable.

| Label flip probability | Joint strategy | Original ceiling | New ceiling | Comparison using the new bound |
|---:|---:|---:|---:|---|
| 0% | 70.7669% | ≤ 69.4910% | ≤ 68.7496% | Joint strategy wins |
| 10% | 69.9177% | ≤ 69.4910% | ≤ 68.7496% | Joint strategy wins |
| 25% | 69.1058% | ≤ 69.4910% | ≤ 68.7496% | Previously inconclusive, joint strategy wins |
| 50% | 68.6346% | ≤ 69.4910% | ≤ 68.7496% | Measuring XY alone reaches 68.6538% |

The flip applies only to the stored ZZ label. The comparator remains ideal. Across the selected budgets, gaps and flip probabilities, the first ceiling establishes 37 strict separations. The new one retains all 37 and adds 17. In the other 18 rows, a fully randomized label makes the fixed quota procedure worse than the explicit all-XY strategy. This last conclusion concerns one procedure. A joint observer could discard the label and use XY on every pair.

[Initial grid](../experiments/parity.csv) · [New ceilings](../experiments/event-bounds.csv) · [Code](../experiments/parity.py) · [Tests](../experiments/test_parity_study.py)

## Proposition

Consider a fixed finite decision tree with $N$ rounds and parameter $e\in[e_A,e_B]$. Assume the nonzero conditional probabilities are differentiable, strictly positive with fixed support, and have continuous derivatives. At each history let $D_i$ be the derivative of the log conditional probability of the next observation. Assume

$$
\mathbb E_e[D_i\mid\text{past}]=0,\qquad
|D_i|\le C,\qquad
\mathbb E_e[D_i^2\mid\text{past}]\le s^2,\qquad s>0.
$$

Write $\Delta=e_B-e_A>0$, $c=s\sqrt{N+1}$, $g=0.798$ and

$$
R=\frac{C+2gs}{24}\left(1+\lceil\log_2 N\rceil\right).
$$

Let $\Phi$ and $\phi$ denote the standard normal distribution function and density. With equal priors, any terminal decision on this record has success probability at most

$$
\min\left\{1,\ \Phi(c\Delta/2)+R\Delta/2\right\}.
$$

This bound also holds for a mixture of such trees with independent random seeds when the same constants apply. For the [separable measurement model](parity.md#one-pair-score), take $C=2$ and $s=1.002$ for the full parameter range of this study. The tree may be designed for the two hypotheses but must use the same history-dependent rules whichever one is true. The restriction to classical memory across pairs is essential to that application.

## Proof

**1. A shifted score inequality.** Write $L=\sum_{i=1}^N D_i$. For every fixed real $\lambda$ and standard normal $Z$, the [smoothing calculation](parity.md#from-a-single-pair-to-an-adaptive-record) applied to $x\mapsto\mathbb E|x-\lambda+\sqrt v Z|$ gives

$$
\mathbb E_e|L-\lambda|\le \mathbb E|cZ-\lambda|+2R.
$$

To see why the shift is harmless, the translated function remains convex and the supremum of its absolute third derivative remains bounded by $1/(2v)$. Replacing a single increment by $sZ$ in the conditional expectation costs at most $(C+2gs)s^2/(12v)$ by Taylor's theorem. Starting with smoothing variance $s^2$ and using $v=s^2,2s^2,\ldots,Ns^2$ gives the claimed remainder. Both scores have mean zero. Thus $(x)_+=(|x|+x)/2$ implies

$$
\mathbb E_e(L-\lambda)_+\le\mathbb E(cZ-\lambda)_+ + R.
$$

This inequality holds for every shift separately at each parameter value.

**2. Differentiate the probability of choosing B.** Let $T$ be the terminal indicator of choosing B and $q(e)=\mathbb E_e T$. A randomized terminal rule can equivalently use $0\le T\le1$. Differentiating the finite sum defining q gives $q'(e)=\mathbb E_e[TL]$. Therefore

$$
q'(e)\le\lambda q(e)+\mathbb E_e(L-\lambda)_+
\le\lambda q(e)+\mathbb E(cZ-\lambda)_+ + R.
$$

Only q was differentiated. We are now free to evaluate the pointwise inequality at a parameter-dependent shift.

**3. Choose a reference curve.** Set $m=(e_A+e_B)/2$, $q_0(e)=\Phi(c(e-m))$ and $\lambda=-c^2(e-m)$. Gaussian integration gives

$$
\mathbb E(cZ-\lambda)_+
=c\phi(\lambda/c)-\lambda\Phi(-\lambda/c)
=q_0'(e)-\lambda q_0(e).
$$

Consequently $d=q-q_0$ satisfies $d'\le\lambda d+R$. Multiply by $w(e)=\exp(c^2(e-m)^2/2)$, whose derivative is $-\lambda w$. We get $(wd)'\le Rw$. Since both endpoint weights are equal and maximal on the segment, integration gives $d(e_B)-d(e_A)\le R\Delta$. Finally,

$$
P_{\rm correct}=\frac{1+q(e_B)-q(e_A)}2
\le\Phi(c\Delta/2)+R\Delta/2.
$$

The Gaussian is a comparison function. The argument includes an explicit remainder at finite N and never assumes that the observed record is normal.

## Computing a reproducible upper endpoint

For $z=c\Delta/2\ge0$ we first round $\sqrt{N+1}$ upward, using an integer square root at nine decimal places. Monotonicity permits evaluating the CDF at that larger argument. Since $\phi(0)<399/1000$, integration of the degree-12 Taylor polynomial for $\exp(-u)$ at $u=x^2/2$ gives

$$
\Phi(z)\le\tfrac12+\frac{399}{1000}
\min\left\{z,\ \sum_{k=0}^{12}\frac{(-1)^k z^{2k+1}}{2^k k!(2k+1)}\right\}.
$$

The omitted Taylor remainder for the exponential is nonpositive for $u\ge0$. The other upper bound follows from $\exp(-u)\le1$. The minimum also ensures that the implementation never exceeds the earlier linear bound with the same rounding. All operations after bounding the square root are rational. The CLI restricts the inputs to a range where the CDF argument stays below 2.

```sh
python experiments/parity.py --gap 81 --flip 25
python experiments/parity.py --check
python -m unittest discover -s tests -p 'test_parity.py' -v
python -m unittest discover -s experiments -p 'test_parity_study.py' -v
```

The first three commands require Python 3.10+ only. The last uses the pinned [research packages](../experiments/requirements.txt). The tests independently integrate the Gaussian envelope, evaluate the shifted inequality on adaptive product measurement trees and check the two comparisons on all 72 rows. In the CSV, join `event_hi` to the original rows by `copies` and `gap`. It does not depend on the joint device's flip rate. The JSON output keeps `comparison` for the original argument and `event_comparison` for this follow-up.

## Interpretation

The question concerns discrimination between known alternatives with uniform prior odds. No part of this result establishes a security parameter, an advantage for all entangled measurements, or a guarantee against collective protocols that retain quantum systems. The quota calculation omits losses, correlated readout errors, drift and calibration uncertainty. A [separate fixed rule](robust-parity.md) allows temporally correlated ZZ errors independent of the ideal outcomes.

For background on Gaussian comparisons for martingales see [Röllin](https://arxiv.org/abs/1710.09115). A different use of Gaussian hypothesis testing appears in [Dong, Roth and Su](https://arxiv.org/abs/1905.02383). The derivation here uses the conditional score bounds stated above. We make no claim that the mathematical argument is new to the literature.
