# A second parity can beat adaptive separable measurements

[Explore both bounds](https://andrsbv.github.io/six-state-boundary/parity.html?flip=0) · [Comparar en español](https://andrsbv.github.io/six-state-boundary/parity.html?flip=0&lang=es)

Consider a source that emits independent copies of one of two specified two-qubit states, with equal prior probabilities. Can an observer gain information by bringing the two qubits of each pair together, even if a separated observer can change measurements after every pair?

**For the two examples below, yes, under the resource model specified here.** Our candidate measures each pair once, jointly reads two commuting parities and retains only a classical record. The comparison allows any adaptive sequence of finite-outcome separable measurements within each pair, with classical memory between pairs. The result concerns state identification. It does not give a key rate or certify an implementation.

[Design record before numerical evaluation](https://github.com/andrsbv/six-state-boundary/blob/4ed348eaf91649f281a546e52d7b1a078f0c2abf/docs/parity-plan.md) · [All 72 comparisons](../experiments/parity.csv) · [Integer calculation](../experiments/parity.py) · [Checks using complex matrices and SciPy](../experiments/test_parity_study.py)

**Follow-up.** The [decision-event bound](event-bound.md) lowers the second example's ceiling to 68.74954%. The original calculation and all 72 rows remain below for comparison.

**Unknown readout rate.** A [fixed rule for correlated ZZ errors](robust-parity.md) uses every pair and needs only an expected error budget and outcome independence. It has a different lower bound.

## Result at nine million pairs

All columns use the same total number of independent pairs. A **ceiling** is an upper bound on the best possible average success for a specified class. The two strategies with reported performance are explicit procedures.

| State indices | All pairs in XY | Adaptive separable ceiling | Joint parity strategy | Unrestricted ceiling |
|---|---:|---:|---:|---:|
| 3921 vs 3922 | 50.23939% | ≤ 50.24063% | 50.26920% | ≤ 50.33798% |
| 3881 vs 3962 | 68.65376% | ≤ 69.49093% | 70.76693% | ≤ 75.44728% |

The first contrast improves the previous [attainable lower bound](resolution.md#would-a-different-measurement-help) for arbitrary measurements. Its practical accuracy remains near chance. The second preserves the same midpoint and increases the distance to 81 steps. The attainable success exceeds the adaptive ceiling by more than **1.276 percentage points** on this contrast. Neither ceiling is asserted to be optimal. The examples were chosen after studying this family, with a rough idea of the promising range.

## 1. Physical model and resource accounting

Write $XY=X\otimes Y$ and likewise for other Pauli products. Set $t=0.46$, $e=h/250000$ and

$$
\rho_e=\frac{I_4+t(XX-YY+ZZ)+eXY}{4}.
$$

The [construction](hidden-xy.md#the-physical-example) gives full-rank physical states on the range here. One hidden index is drawn for the entire run. The observer knows the two alternatives, axes and response law. No auxiliary system carries information about the index.

- **Adaptive separable comparator.** On each fresh pair, select any finite-outcome POVM whose effects are separable across the two qubits. The choice may depend on the full previous classical record. Allow classical randomness and any final decision rule. Early stopping is included by padding the unused positions with trivial measurements.
- **Joint parity strategy.** An entangled measurement is permitted within a pair. No quantum information persists to the next pair. Any quota miss is counted as a fair guess.
- **Unrestricted comparator.** The [fidelity ceiling](resolution.md#derivation-and-rounding) even allows a collective measurement across all pairs.

The first class includes protocols using only local operations and classical communication on one pair at a time. It excludes protocols that preserve quantum systems between pairs, including local quantum memories that enable collective operations on each party's register. A separated lab cannot assume access to the entangled measurement. Matching the number of pairs does not match implementation cost.

## 2. An attainable procedure

The operators $ZZ$ and $XY$ commute and their product is $YX$. Their joint projectors

$$
P_{zx}=\tfrac14(I_4+zZZ)(I_4+xXY),\qquad z,x\in\{-1,+1\}
$$

have rank one with maximally mixed one-qubit reductions. Orthogonality gives $\Pr_e(z,x)=(1+zt+xe)/4$ because $\langle YX\rangle=0$. An independent flip of the recorded z sign with known probability $r$ replaces t by $t_r=t(1-2r)$. The marginal label frequency stays independent of the index, yet it changes the conditional contrast,

$$
p_z(e)=\Pr_e(x=+1\mid z)=\frac12\left(1+\frac{e}{1+zt_r}\right).
$$

The less frequent negative label makes the same change in e more visible. For example, at $r=0$ the conditional slope in the negative group is $1.46/0.54$ times the slope in the positive group.

For $N$ pairs, retain the first $q_z$ observations per label,

$$
q_z=\left\lfloor N(1+zt_r)/2\right\rfloor-\left\lceil 10\sqrt{N}/3\right\rceil.
$$

Let $M$ be the number of positive labels. If $M$ falls outside $[q_+,N-q_-]$, guess fairly. Otherwise let $S_z$ count positive x outcomes in the retained group. Weight $S_+$ by $1-t_r$ and $S_-$ by $1+t_r$, then compare their weighted sum to the midpoint of its expectations under A and B. Choose B on equality. The weights emphasize the larger conditional slope. They are fixed before observing outcomes.

At nine million pairs with a perfect label, the quotas are 6,560,000 and 2,420,000. Both contrasts use the same integer rule

$$
27S_+ + 73S_-\ \ge\ 180407298 \quad\Longrightarrow\quad \text{choose B}.
$$

The 20,000 unused pairs still count. The quota miss probability lies between $5.9791\times10^{-14}$ and $5.9792\times10^{-14}$.

### Evaluating this rule without sampling

$M$ is binomial with parameters $N,(1+t_r)/2$. Conditional on any successful label sequence, the retained counts are independent binomials with parameters $q_z,p_z(e)$. Their distribution is identical for every such sequence. This proves the same independence after conditioning only on meeting the quotas.

Let $m$ be the probability of meeting both quotas, and $A_h$ the probability of choosing A given success and index h. The total success probability is

$$
P_{\rm pair}=\tfrac12+\tfrac{m}{2}(A_a-A_b).
$$

For integer weights $u,v$ and cutoff k, each term for $S_+=i$ needs one cumulative probability through $\lfloor(k-1-ui)/v\rfloor$ in the second group. A prefix sum avoids forming the full Cartesian product.

[The integer implementation](../experiments/integer_mass.py) rounds weights outwards from each binomial mode. When a lower weight vanishes, the current upper weight bounds the rest of that tail by monotonicity. For two distributions, multiply the retained lower bounds. Add the entire possible omitted product mass to the retained upper numerator, counting the overlap of the omissions just once. Divide by the opposite bounds on the normalizers. The [single-binomial argument](../REVIEW.md#why-the-quick-check-is-different) also checks the XY baseline. Decimal endpoints in the CSV are rounded outward again.

## 3. An upper bound for adaptive separable measurements

This argument concerns **all** decision trees in the first class, including choices tailored to the known hypotheses. The strategy is fixed as the true parameter varies between them. It has no access to the unknown value except through past outcomes.

### One-pair score

Refine each nonzero separable effect into positive product terms. Each term has the form $\lambda(I+a\cdot\sigma)\otimes(I+b\cdot\sigma)$, where $\lambda>0$ and both Bloch vectors have norm at most one. Use $a,b$ here only for Bloch vectors. Define

$$
d=a_xb_x-a_yb_y+a_zb_z,\qquad w=a_xb_y,\qquad u=td+ew.
$$

The term has probability $\lambda(1+u)$ and log-likelihood derivative $D=w/(1+u)$ with respect to e. Completeness gives $\sum\lambda=1$, $\sum\lambda u=\sum\lambda w=0$. A coarse outcome's score is the probability-weighted average of its refined scores, so the second moment cannot increase. The following bounds therefore hold for the actual observations.

First, $|D|\le 1/(1-t-e)\le2$ throughout $0\le e\le4042/250000$. To bound the variance, note

$$
|d|\le |b_x|+\sqrt{a_y^2+a_z^2}
\le\sqrt{1-b_y^2}+\sqrt{1-a_x^2}
\le 2\sqrt{1-w^2}.
$$

Consequently $w^2\le1-d^2/4$. Completing the square in $|d|$ gives

$$
w^2+u^2-1
\le -(1/4-t^2)d^2+2te|d|+e^2
\le\frac{e^2}{1-4t^2}.
$$

This step uses $t<1/2$. Substitute $w^2/(1+u)=1-u+(w^2+u^2-1)/(1+u)$ and sum with weights $\lambda$. At every history,

$$
\mathbb E_e[D\mid\mathrm{past}]=0,\qquad
\mathbb E_e[D^2\mid\mathrm{past}]
\le 1+\frac{e^2}{(1-4t^2)(1-t-e)}
\le s^2,\qquad s=1.002.
$$

### From a single pair to an adaptive record

For a fixed classical random seed, the score of a complete record is the sum $L_N=\sum_i D_i$ of its conditional scores. Each increment has conditional mean zero, magnitude at most 2, conditional variance at most $s^2$ and conditional third absolute moment at most $2s^2$. The bound below is uniform in the seed, so averaging over independent strategy randomness preserves it.

A variance bound alone loses too much for these examples. We compare the expected absolute score with a smoothed Gaussian expectation. For a standard normal Z with density $\phi$ and $v>0$, put $f_v(x)=\mathbb E|x+\sqrt v Z|$. Convexity gives $f_v(x)\ge|x|$ and $f_v''\ge0$. Differentiating gives

$$
f_v''(x)=\frac{2}{\sqrt v}\phi(x/\sqrt v),\qquad
\|f_v'''\|_\infty=\frac{2\phi(1)}{v}<\frac{1}{2v}.
$$

Taylor-expand $f_v(x+D_i)$ and $f_v(x+sZ)$ through second order about the same x, conditionally on the past. Linear terms vanish. The second-order contribution from $D_i$ is no larger. Bound both remainders by the third derivative times the corresponding third absolute moment divided by six. Since $\mathbb E|Z|^3=2\sqrt{2/\pi}$ and $g=0.798>\sqrt{2/\pi}$, this yields

$$
\mathbb E[f_v(x+D_i)\mid\mathrm{past}]
\le f_{v+s^2}(x)+\frac{(2+2gs)s^2}{12v}.
$$

Start from $|L_N|\le f_{s^2}(L_N)$ and work backwards with $x=L_{i-1}$ and $v=(N-i+1)s^2$. The sum telescopes to

$$
\mathbb E|L_N|\le gs\sqrt{N+1}
   +\frac{2+2gs}{12}\left(1+\lceil\log_2 N\rceil\right)=U_N.
$$

Here the harmonic sum is bounded by grouping indices between successive powers of two. No Gaussian approximation to the observed counts or assumption of independent score increments enters the inequality.

### Turning the bound into a decision limit

Let $P_e$ be the law of the record for this decision tree. All nonzero branches have positive probabilities throughout the parameter segment, so $\partial_e P_e(y)=P_e(y)L_N(y)$ for each record y. Integrate over e before summing absolute differences,

$$
\mathrm{TV}(P_{e_A},P_{e_B})
\le \tfrac12\int_{e_A}^{e_B}\mathbb E_e |L_N|\,de
\le \tfrac12(e_B-e_A)U_N.
$$

With equal prior probabilities the best success probability is $(1+\mathrm{TV})/2$. Thus every strategy in the comparator class satisfies

$$
P_{\rm sep}\le \min\left(1,\ \tfrac12+\frac{e_B-e_A}{4}U_N\right).
$$

The [code](../experiments/parity.py) rounds $\sqrt{N+1}$ up to a multiple of $10^{-9}$ using an integer square root. Every other constant in this ceiling is rational. Comparing this upper endpoint against the lower endpoint of the explicit procedure gives the stated strict inequalities.

## 4. Where the argument stops

At nine million copies for 3881 versus 3962 the comparator ceiling stays at 69.49093% as only the joint strategy's recorded ZZ sign is disturbed.

| Independent ZZ flip rate | Pair rule accuracy | Does its lower bound exceed the separable ceiling? |
|---:|---:|---|
| 0% | 70.7669% | Yes |
| 10% | 69.9177% | Yes |
| 25% | 69.1058% | Inconclusive |
| 50% | 68.6346% | No. All-XY already does better. |

At a 50% flip probability the label carries no useful conditioning information. The procedure discards observations to meet its equal quotas and loses to using every pair in XY. For larger gaps the analytic upper bound can become loose or even one. Across the 72 design points, 37 establish a strict advantage and 35 do not. These are deterministic comparisons on a chosen grid. The fraction of successful rows has no statistical interpretation.

## 5. Reproduction and checks

From the repository root with Python 3.10 or later, run

```sh
python experiments/parity.py
python experiments/parity.py --gap 81 --flip 10
python experiments/parity.py --gap 81 --counts 3315227 1245153
python experiments/parity.py --check
python -m unittest discover -s tests -p 'test_parity.py' -v
```

`--counts` takes the numbers of XY-positive observations in the **first complete quotas**, plus group first. The example lies exactly on the B threshold. If either quota is short, the stipulated rule guesses fairly. Do not pass total positive counts from untrimmed groups. The command accepts 1000 to 10000000 copies, odd gaps 1 through 241 and integer flip percentages 0 through 50. Only `--write` replaces the two reference CSVs. The original numerical results remain in `parity.csv`. The follow-up bounds are in `event-bounds.csv`.

The standard-library tests exhaust small supports and compute an entire 1000-pair design using exact integer binomial coefficients. With Python 3.12 and `experiments/requirements.txt`, run `python -m unittest discover -s experiments -p 'test_parity_study.py' -v`. These checks construct the four complex projectors, recompute the grid by conditioning in reverse order with SciPy, test score inequalities on product effects and enumerate a small adaptive measurement tree. The grid check allows $10^{-9}$ absolute error in the SciPy calculation. Testing selected measurements is a check on the algebra. The universal claim relies on the proof.

## Relation to previous work

- [Kaufmann, Quadeer and Elkouss](https://arxiv.org/pdf/2503.11454#page=9) discuss uniform mismatched Pauli outcomes for Bell-diagonal states. Here a known off-diagonal perturbation is the parameter of interest. The task is binary discrimination.
- [Matthews, Wehner and Winter](https://arxiv.org/abs/0810.2327) study distinguishability with restricted measurement families. [Cheng, Winter and Yu](https://arxiv.org/abs/2011.13063) consider many-copy discrimination under locality constraints. Our comparator uses a fresh pair at each step and keeps only classical information across steps.
- [Röllin](https://arxiv.org/abs/1710.09115) gives background on quantitative martingale comparisons. The one-sided smoothing inequality above is derived explicitly for this argument. It does not require a lower bound on the accumulated conditional variance.

This analysis follows the archived design. It is a mathematical case study with synthetic states. It makes no priority claim. The derivation and software have not received independent peer review.
