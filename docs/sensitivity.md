# How far can a calibration move before the sign changes?

Consider two triples of **known** X, Y and Z error probabilities. What is the smallest change, measured by the largest change in any one axis, that reaches the six-state boundary? A second version keeps the average error unchanged.

[Try the comparison](https://andrsbv.github.io/six-state-boundary/?lang=en#sensitivity) · [Source](../sixstate/sensitivity.py) · [Independent optimization checks](../experiments/test_sensitivity.py)

| Input rates (%) | Mean may move | Mean held fixed |
|---|---:|---:|
| A · 28, 28, 28 | 0.36068 pp | 1.68858 pp |
| B · 23, 28, 33 | 0.84148 pp | 3.31142 pp |

A **percentage point** (pp) is a difference in rates. In A, lowering all three rates from 28% to about 27.63932% reaches zero. With the mean locked, one nearest triple is approximately 29.68858%, 27.15571%, 27.15571%. The result can be nonunique. Ties for the maximum are resolved in X, Y, Z order.

The following derivation uses the [Pauli model and domain](geometry.md) and the criterion from [Mishra and Senthilkumar, Corollary 1](https://arxiv.org/pdf/2612.06566#page=3). It is an independent calculation for this tool. No priority or peer review is claimed.

## Objective

For a physical point $q$ in the half cube, minimize $r=\lVert x-q\rVert_\infty$ over physical points $x$ satisfying $D(x)=0$. Below that distance, continuity and convexity of the domain guarantee that the **strict** sign is unchanged. At exactly that distance a boundary point is attainable. Reaching equality does not imply reaching the opposite strict sign. At some means only one strict sign is available.

## Mean allowed to change

Write $S=\sum q_i$, $t=\max q_i$, $A=1-S+t$, $b=4A+1-2t$. For a common signed displacement $u$, the order of the three rates is preserved, so the same largest axis still maximizes the polynomial.

$$D(q+u\mathbf{1})=D(q)-bu+5u^2.$$

Every margin is nonincreasing in each coordinate on the half cube. For a positive starting sign the smallest possible score in a box of radius $r$ occurs at the upper corner, until that corner exits the cube. For a negative sign the largest score occurs at the lower corner, until it exits the physical region.

- Increasing all coordinates preserves the triangle inequalities. By the time the largest reaches $1/2$, the other two sum to at least $1/2$, giving $D\le 0$.
- Decreasing all coordinates reaches the physical face where the largest equals the sum of the other two at or before the smallest becomes zero. With largest coordinate $z$ on this face, $D=(1-z)(1-2z)\ge0$.

Thus the relevant corner reaches the boundary while still physical. No smaller box intersects the boundary. The first root, written to avoid cancellation near zero, gives an attaining point and its radius.

$$u=\frac{2D(q)}{b+\sqrt{b^2-20D(q)}},\qquad x=q+u\mathbf1,\qquad r=|u|.$$

## Mean held fixed

Here the additional constraint is $\sum x_i=S$. The [slice calculation](geometry.md#a-complete-slice-at-fixed-mean) gives the unique largest rate $t_0$ at equality. A fixed-mean boundary exists precisely when $(5-\sqrt5)/10\le S/3\le 1/3$.

- For $D<0$, some coordinate must increase by at least $t_0-t$. Raise a largest one to $t_0$ and shrink the other two proportionally to preserve the sum. Their combined decrease equals that increase. The resulting maximum is $t_0$, within the physical cap.
- For $D>0$, remove the excess $E=\sum_i(q_i-t_0)_+$ and distribute it among the lower coordinates proportionally to their remaining room below $t_0$. There is enough room because $3t_0\ge S$. With one excessive axis, that axis must lose at least $E$. With two excessive axes, the third must gain at least $E$. In either case the construction attains radius $E$.

The implementation returns a zero radius for scores within the existing $10^{-12}$ numerical boundary tolerance. An absent fixed-mean boundary is returned as `null`. All JSON values use fractions.

## Verification and limits

```sh
python -m sixstate sensitivity 0.23 0.28 0.33
python -m unittest discover -s tests -p 'test_sensitivity.py'
python -m pip install -r experiments/requirements.txt
python -m unittest discover -s experiments -p 'test_sensitivity.py'
```

The independent checks evaluate the criterion in Bell weights, solve for the free displacement numerically and minimize over each of the three fixed-mean faces by linear programming. The standard-library suite checks physicality, conservation, ties, extremes and smaller boxes.

These are deterministic distances for specified channel probabilities. They say nothing about how likely a shift is. Substituting noisy frequencies does not produce a confidence bound. The separate sampling experiment assumes stationarity. Neither calculation certifies a finite key.
