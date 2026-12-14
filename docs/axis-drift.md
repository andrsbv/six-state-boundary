# Can one random local operation protect a joint measurement?

A small rotation can put a large background correlation in the same channel as a weak signal. A fair, private choice between doing nothing and applying a Pauli Y reverses the sign of that background. The remaining attenuation is quadratic in a small angle.

[**Open the calibration map**](https://andrsbv.github.io/six-state-boundary/axis.html) · [Abrir en español](https://andrsbv.github.io/six-state-boundary/axis.html?lang=es) · [Design record](https://github.com/andrsbv/six-state-boundary/blob/ac586d7f23af112fcf2489f8cb56b53595d62771/docs/axis-plan.md) · [18 comparisons](../experiments/axis-drift.csv) · [Implementation](../experiments/axis_drift.py) · [Independent checks](../experiments/test_axis_study.py)

**What if the Y pulse is imperfect?** The [pulse study](pulse.md) relaxes this assumption at 3° analyzer drift. It gives two pulses with identical average fidelity and opposite comparisons against ideal measurements.

## What the numbers mean

One of two known states is chosen with equal probability. The source emits nine million independent pairs, at index 3881 or 3962. We allow an unknown rotation on **each** pair. The guarantee averages the worst accuracy under A and the worst accuracy under B. The two worst schedules may differ.

| Allowed absolute angle | Result in this model |
|---|---|
| 0.011° | Even the best decoder on a fixed apparatus has worst-case success at most 68.0738%. Ideal XY alone reaches 68.6538%. |
| 3° | Private random control puts the optimal guaranteed success between **69.4956% and 69.5953%**. |
| 3.769° | The constructive floor is 0.687495608675. It still exceeds the ideal separable ceiling of 0.687495321753, by a very small margin. |
| 3.850° | The comparison with ideal separable measurements is unresolved. |
| 3.941° | Even optimal control and decoding in the specified family give at most 0.686532367822. Ideal XY reaches at least 0.686537612904. |
| 11.606° | The minimax success is exactly 50%, for any number of pairs at these two indices. |

The interval from 3.769° to 3.941° brackets the loss of the guaranteed advantage. Neither endpoint is presented as the exact crossing. A tolerance permits every smaller rotation, so enlarging it can only lower the minimax value. The fixed-apparatus bound at 0.011° remains valid at 3°.

The one-step contrast at the same budget is much harder. Its corresponding witnesses are 0.421° and 0.440°, with complete overlap by 1.294°. Across the original 18 combinations at 3°, twelve clear the ideal separable ceiling, three fall below ideal XY with a nonzero contrast, and three become indistinguishable.

## Experiment and resources

Write $XY=X\otimes Y$ and similarly for other Pauli products. Use the [source family](parity.md#1-physical-model-and-resource-accounting)

$$
\rho_e=\tfrac14[I+t(XX-YY+ZZ)+eXY],\qquad t=0.46,\qquad e=h/250000.
$$

Let $e_A=a/250000<e_B=b/250000$. On pair $i$ the apparatus jointly measures $ZZ$ and $X\otimes(Y\cos\theta_i+X\sin\theta_i)$, where $|\theta_i|\le\alpha\le25^\circ$. The observables commute. The second qubit can receive either identity ($s_i=+1$) or a **trusted** Pauli Y ($s_i=-1$) before this measurement. Multiply the raw ZZ result by $s_i$ to get $z_i$. Keep the other sign $x_i$ unchanged.

Allow any history-dependent choices between these two controls, private randomness, classical memory and any decision using the complete record. There is no quantum storage across pairs. The entire angle schedule is fixed before the control coins and measurements. A fixed apparatus has only the identity option. The joint analyzer and the trusted pulse are additional resources. Both methods count every input pair.

For a policy and decoder $\pi$ write

$$
V_N(\alpha)=\sup_\pi \frac{1}{2}\left[
\inf_{\theta^N} P_{A,\theta^N}^\pi(\text{choose A})
+\inf_{\theta^N} P_{B,\theta^N}^\pi(\text{choose B})\right].
$$

The two infima specify a conservative uncertainty model. If a lab knows a single common offset is shared by the two alternatives, the lower guarantee still holds. The upper bounds that use different schedules need not apply to that smaller uncertainty set.

## Exact reduction to a simple test

Define $p_u(z,x)=(1+tz+xu)/4$ and $c=\cos\alpha$. Let $\operatorname{TV}(P,Q)=\tfrac12\sum_y|P(y)-Q(y)|$.

**Proposition.** For every positive integer $N$ the optimal guaranteed accuracy in this two-control experiment is

$$
V_N(\alpha)=
\begin{cases}
\frac12\left[1+\operatorname{TV}(p_{e_A}^{\otimes N},p_{ce_B}^{\otimes N})\right],
& ce_B>e_A,\\
1/2,& ce_B\le e_A.
\end{cases}
$$

**Physical law.** Conjugation by Y reverses X and Z on the second qubit. The sign correction restores ZZ. Using $(ZZ)(XY)=YX$ and $(ZZ)(XX)=-YY$ gives

$$
P_e(z,x\mid s,\theta)
=\frac{1+tz+x[e\cos\theta+s t(1+z)\sin\theta]}{4}.
$$

Thus the $z=+1$ group receives a background $2st\sin\theta$. The $z=-1$ group has none. The ZZ marginal is independent of the source and angle.

**Attainment.** Choose each $s_i$ by an independent fair private coin. After sign correction ignore the coins. Averaging the two conditional laws leaves the independent distributions $p_{e\cos\theta_i}$. When $ce_B>e_A$, compare the two endpoint product likelihoods, choosing B on equality. For each fixed $z$ the ratio

$$
\frac{1+tz+xce_B}{1+tz+xe_A}
$$

is larger at $x=+1$ than at $x=-1$. Conditional on the ZZ sequence, the event of choosing B is increasing in the XY signs. Couple each sign using a uniform variate at success probability $(1+u/(1+tz))/2$. Under A the largest probability of choosing B occurs at $u_i=e_A$. Under B the largest probability of choosing A occurs at $u_i=ce_B$. Both endpoints are feasible. Taking the larger weighted likelihood at each record gives the displayed total variation formula.

**Converse including retained coins.** For A take all angles zero. For B average over schedules with independent angles $+\alpha$ and $-\alpha$ of equal probability. An infimum over deterministic schedules is at most this average. The fresh angle sign is independent of any control based on the past. Even conditional on the chosen control and history, the corrected output has law $p_{ce_B}$ under the B mixture and $p_{e_A}$ under A. Control kernels are the same under both sources and cancel in the likelihood ratio. Equivalently, a simulator can append the controls to the endpoint observations using only the policy's own randomness. No such policy can improve on the simple test.

If $ce_B\le e_A$, replace $\alpha$ in the B mixture by $\arccos(e_A/e_B)$. The record distributions now agree exactly, including the controls. A fair guess attains the resulting upper bound. The statement concerns the worst case for this analyzer. The underlying quantum states remain different.

## Why a predictable pulse sequence can fail

Take opposite tilts $+\theta_*$ under A and $-\theta_*$ under B, with

$$
\tan\theta_*=(e_B-e_A)/(4t).
$$

The positive ZZ group's entire distribution agrees under the two sources. A publicly fixed pulse pattern $s_i$ permits the same construction by multiplying each of these angles by $s_i$. Announcing the signs before the angles are set removes the protection. This calculation also shows the importance of an error process that cannot react to a fresh control choice.

Only the negative group varies. Index that group by $u=e\cos\theta_*$ and hold the other group's probabilities fixed along the path between hypotheses. The score is zero in the positive group and $x/(1-t+xu)$ in the negative group. The width of the path is at most $e_B-e_A$. For the full two-group endpoint test both groups vary, and its path has width $ce_B-e_A$ when positive.

## Finite numerical bounds

The exact formula has an exponentially large sample space. The CSV uses computable bounds in both directions.

**Upper.** For a varying group with $d_z=1+tz$, the contribution to the second moment of the score is

$$
\sum_{x=\pm1}\frac{1}{4(d_z+xu)}
=\frac{d_z}{2(d_z^2-u^2)}.
$$

For $|u|\le4042/250000$, the score magnitude is below 2. Its standard deviation is at most 0.963 for the negative group alone and 1.127 for both groups combined. The implementation checks these rational inequalities before using the [decision-event bound](event-bound.md#proposition) with the corresponding width. The all-XY baseline and the adaptive separable ceiling use the original calibrated source indices. The latter covers all finite-outcome separable measurements on each fresh pair with classical memory.

**Lower.** The [quota decision](parity.md#2-an-attainable-procedure) with no label flips is monotone in the retained XY signs. A quota miss is charged as a fair guess. Use the midpoint cutoff for indices $a$ and $b c_{\rm lo}$, where $c_{\rm lo}\le c$. The coupling above still applies to that rule. The rounded B endpoint is harder to distinguish. Independent binomial weight enclosures give an attainable lower bound. This procedure uses two retained counts. The optimal likelihood rule uses all four corrected counts.

**Rounding and search.** Bracket $\pi$ by 3.141592653589793 and 3.141592653589794, checked using Machin's identity in the [arithmetic tests](../tests/test_axis_drift.py). Enclose sine and cosine by alternating sums through indices 7 and 8 on $[0,25^\circ]$ and round out to 15 decimals. For the converse use the upper cosine endpoint. For the fixed-axis witness check $4t\sin\alpha\ge(e_B-e_A)\cos\alpha$ in the conservative direction. The search returns successful witnesses verified after outward rounding. It makes no optimality assumption about the rounded quota cutoff. The blind column is the first millidegree with complete overlap. The preceding grid point is checked separately.

## Run a comparison or classify an aggregate table

Python 3.10+ from the repository root is sufficient for these commands.

```sh
python experiments/axis_drift.py --copies 9000000 --gap 81 --mdeg 3000
python experiments/axis_drift.py --mdeg 3000 --counts 3320250 3249750 1250250 1179750
python experiments/axis_drift.py --check
python -m unittest discover -s tests -p 'test_axis_drift.py' -v
```

Angles are in millidegrees. Counts are synthetic in the example. Supply **all** pairs after fair private control and ZZ correction, in order $(++,+-,-+,--)$ with ZZ first. The example selects A. The natural log likelihood ratio for B over A is about −0.02926. This is weak evidence. The program encloses each $\log(1+x)$ with seven terms and a tail bounded by $|x|^8/[8(1-|x|)]$. It returns `undetermined` when rounding cannot settle the sign, or `fair_guess` on overlap. A table cannot prove the pulse sequence was private or calibrated.

The [offline browser test](axis-test.js) uses integer numerators and denominators for the cosine sums, then rounds each log term out at 24 decimal places. Only the displayed score is converted to floating point. [288 cross-checks](../tests/test_axis_browser.py) compare decisions and both endpoints against the Python calculation. The map uses the published bounds at 3° and monotone guarantees from neighboring witnesses at other angles. The command shown below the map recomputes bounds at the selected tolerance. Counts never enter a shared link.

With the [research dependencies](../experiments/requirements.txt), run `python -m unittest discover -s experiments -p 'test_axis_study.py' -v`. It reconstructs the matrices, enumerates short records, tests a history-dependent policy, checks both ambiguity constructions and recomputes large probabilities by summing the opposite binomial tail in SciPy.

## Scope and related work

The model isolates one angular error. It assumes ideal ZZ reporting, trusted Y control, independent source copies and a measurement law fixed independently of the coin sequence. It does not combine the angular bounds with the [25% readout model](robust-parity.md). No hardware performance, cryptographic key rate, or priority claim follows.

- [Rosset et al.](https://doi.org/10.1103/PhysRevA.86.062325) study imperfect measurement settings in tomography and entanglement witnesses.
- [Wallman and Emerson](https://doi.org/10.1103/PhysRevA.94.052325) study randomized compiling. Here a single local control cancels an odd term in a particular observation law.
- [Fauß and Zoubir, Section III](https://arxiv.org/abs/1510.04524) discuss stochastic dominance and least favorable distributions in robust testing. The derivation above also handles the retained control history.
- [Kaufmann, Quadeer and Elkouss](https://doi.org/10.1103/5f1m-p865) study Bell-diagonal state estimation. This example includes an off-diagonal XY correlation and asks for a binary decision.
