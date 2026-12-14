# Same gate fidelity, opposite decisions

A controller can rotate by the wrong amount or around the wrong axis. Would a single average fidelity tell us whether its advantage survives?

Consider a joint analyzer with up to 3° of drift. It must distinguish the same two sources as the [ideal pulse study](axis-drift.md) with nine million pairs. In this model **the direction of the control error changes the answer**, even when every applied pulse has the same average gate fidelity in both experiments.

| Error in the nominal half turn | Guaranteed identification accuracy | Comparison |
|---|---:|---|
| Rotation off by 0.004°, axis correct | At least 69.4892% | One implementable rule beats the ideal separable ceiling of 68.7496%. |
| Axis azimuth off by 0.002°, rotation correct | At most 68.6405% | Even the best allowed policy falls below the 68.6537% attained by ideal XY. |

Percentages in inequalities round outwards. The exact decimal enclosures, including the comparators, are available via `python experiments/pulse.py --matched`. Bounds refer to worst-case schedules. A particular run can perform better or worse.

[Design recorded before the grid](https://github.com/andrsbv/six-state-boundary/blob/f7017c0a1bef72b09bcb169ad104c3594c2ed90f/docs/pulse-plan.md) · [88 cases](../experiments/pulse.csv) · [Bound calculation](../experiments/pulse.py) · [Rational tests](../tests/test_pulse.py) · [Independent matrix and convolution tests](../experiments/test_pulse_study.py)

[**Compare matched pulses**](https://andrsbv.github.io/six-state-boundary/pulse.html) · [Comparar en español](https://andrsbv.github.io/six-state-boundary/pulse.html?lang=es) · [Jump to the two-error map](https://andrsbv.github.io/six-state-boundary/pulse.html#map)

## Decision problem

Let $XY=X\otimes Y$ and similarly for the other Pauli products. The source is chosen once with equal priors and emits $N=9{,}000{,}000$ independent copies of

$$
\rho_e=\tfrac14[I+t(XX-YY+ZZ)+eXY],\quad t=0.46,\quad
e_A=3881/250000,\quad e_B=3962/250000.
$$

On each pair choose identity or apply a pulse on the second qubit before jointly reading $ZZ$ and $X\otimes(Y\cos\theta+X\sin\theta)$. The pulse is

$$
U_{\delta,\phi}=\cos((\pi+\delta)/2)I-i\sin((\pi+\delta)/2)(Y\cos\phi+X\sin\phi).
$$

Negate the reported ZZ sign whenever a pulse was requested. Call the corrected signs $z,x$, in that order. The analyzer angle satisfies $|\theta|\le\alpha=3^\circ$. The rotation error satisfies $|\delta|\le D$ and the axis phase satisfies $|\phi|\le\gamma$. The three sequences can vary together but must be fixed before any private choices or measurements. No auxiliary pairs, loss, extra readout errors or quantum memory between pairs are included.

We bound the supremum over policies of the average of the two worst conditional success probabilities, as [defined previously](axis-drift.md#experiment-and-resources), with the infima now over all three sequences. The worst schedules may differ under A and B. A policy may use private randomness, classical memory, the control record and all the outcomes. We compare with an ideal separable observer, who gets the same pairs and may adapt any finite-outcome separable measurement on each fresh pair. The joint analyzer has an additional physical resource.

## Why match fidelity?

Relative to the ideal gate $-iY$, the trace overlap has magnitude $2|\cos(\delta/2)\cos\phi|$. For a qubit unitary the [average gate fidelity formula](https://arxiv.org/abs/quant-ph/0205035) therefore gives

$$
1-F_{\rm avg}=\frac23\left[1-\cos^2(\delta/2)\cos^2\phi\right].
$$

Set $g=0.002^\circ$. The errors $(\pm2g,0)$ and $(0,\pm g)$ have identical infidelity $2\sin^2(g)/3$, between $8.12$ and $8.13$ times $10^{-10}$. The rotation lower bound holds throughout its box, hence also when every pulse is exactly at its edge. The phase upper bound below uses only edge phases. Thus the comparison survives restricting **both** experiments to the indicated magnitudes with unknown signs. This example concerns a weak signal under a deliberately stringent uncertainty model. The numbers are not device specifications.

## What the pulse does to the measurement

Write $w=\sin^2(\delta/2)$ and $\theta'=2\phi-\theta$. The identity law is

$$
P_e(z,x;\theta)=\frac14[1+tz+x(e\cos\theta+t(1+z)\sin\theta)].
$$

The corrected pulse law is exactly

$$
(1-w)P_e(z,x;\theta')+wP_e(-z,x;\theta).
$$

To check this, decompose the rotation of Bob's Pauli vector into its in-plane and transverse parts. In the plane the transformation is $wI+(1-w)(2nn^T-I)$, with $n=(\sin\phi,\cos\phi)$ in X,Y coordinates. The reflection sends $\theta$ to $\theta'$. The Z component of the rotated Z axis is $2w-1$. All mixed correlations with one Z and one transverse axis vanish on this state. Apply these facts to both signs and their product, using $(ZZ)(XY)=YX$ and $(ZZ)(XX)=-YY$. The sign change in the second term accounts for a correction applied even when the observation behaves like an unpulsed one. This identity holds for these probabilities. It does not identify the coherent channel with a stochastic channel on other inputs.

The rotation error enters through $w$, which is quadratic near zero. In the reflected direction the phase enters through $2\phi$, which can contribute to first order.

## An attainable rule

Independently request a pulse on each pair with probability $p$ and discard that choice after correcting $z$. Use the score $L=x(1-tz)$. For one pair, averaging over the coin gives

$$
\begin{aligned}
\mathbb E L &= e\cos\theta+t k(w)\sin\theta \\
&\quad+2p(1-w)\sin\phi\,[t(1-t)\cos(\phi-\theta)-e\sin(\phi-\theta)],\\
k(w)&=(1-2p)(1-t)+2pw .
\end{aligned}
$$

Let $W$ bound $(1-\cos D)/2$ from above. With a fair coin, $k$ ranges from 0 to $W$. To shrink the largest absolute residual, solve $k(0)=-k(W)$, giving

$$
p_*=\frac{1-t}{2(1-t)-W}.
$$

Both endpoints decrease with $p$ on this domain. At their balance the largest absolute endpoint is minimized. This optimizes only the residual term. Round $p_*$ to the nearest part per million and recompute both endpoints using that actual coin. Define

$$
R=t\max(|k(0)|,|k(W)|),\qquad
H=2p\sin\gamma\, [t(1-t)+e_B\sin(\alpha+\gamma)].
$$

Here $H$ bounds the phase term in absolute value. Bounding the remaining sinusoid both term by term and by its amplitude gives

$$
a_+=\min(e_A+R\sin\alpha,\sqrt{e_A^2+R^2})+H,\qquad
b_-=e_B\cos\alpha-R\sin\alpha-H.
$$

These bound the A mean from above and the B mean from below. Put $M=e_B+R\sin\alpha+H$. Since $\mathbb E z=t(1-2pw)$ and $L^2=1+t^2-2tz$, we obtain

$$
v_-=1-t^2-M^2\le\operatorname{Var}L\le 1-t^2+4t^2pW=v_+,
\qquad |L-\mathbb E L|\le 1+t+M=C.
$$

For each deterministic schedule the scores are independent and need not be identically distributed. The sum of their centered absolute third moments is at most $C$ times their total variance. The [general Berry–Esseen bound](https://www.mathnet.ru/eng/ia252) permits the conservative coefficient 0.56. Thus either conditional success probability at the midpoint cutoff is at least

$$
\Phi\left(\frac{\sqrt N(b_- - a_+)}{2\sqrt{v_+}}\right)
-\frac{0.56 C}{\sqrt{Nv_-}}.
$$

The implementation checks positive separation and variance. The normal CDF is continuous, so the same error bound holds at left limits. Choose B on equality. Using all four counts, the exact integer comparison is

$$
27(n_{++}-n_{+-})+73(n_{-+}-n_{--})\ \ge\
\left\lceil 50N(a_++b_-)/2\right\rceil.
$$

## Can the fair coin catch up by changing the threshold?

At $D=3^\circ,\gamma=0$, use $p=500317/1000000$ and choose B from score 7,052,135 up. This guarantees **at least 68.9475%**. For independent fair choices, **every threshold on this same sum** guarantees at most **68.3943%**. The improvement in worst-case success exceeds 0.55 percentage points. This comparison leaves other fair-coin statistics and decoders open.

Here is a witness against all such fair thresholds. Set $\delta=3^\circ$ for both sources and take $\theta_A=1^\circ,\theta_B=-3^\circ$ throughout. Use the actual $w=\sin^2(1.5^\circ)$. The fair mean difference is

$$
G=e_B\cos 3^\circ-e_A\cos 1^\circ-tw(\sin 1^\circ+\sin 3^\circ)>0 .
$$

For each source, replace the sum by its approximating normal with error at most $0.56C/\sqrt{Nv_-}$, using the fair envelope. Change each normal standard deviation to $\sqrt{Nv_-}$. The CDF cost is at most $(\sqrt{v_+/v_-}-1)/4$ because its derivative with respect to log scale has magnitude at most $\max_x |x|\Phi'(x)<1/4$ and $\log r\le r-1$. For the resulting equal-variance normals the best threshold is their midpoint. Add both costs to $\Phi(\sqrt N G/(2\sqrt{v_-}))$ to obtain the claimed ceiling. An infimum over schedules can only lower success.

An independent floating point convolution on these two particular schedules gives 68.3488% for the prescribed fair rule and 69.0059% for the balanced rule. It verifies the scale of the effect. The guarantees above come from the inequalities.

## An upper bound with the entire control record

Take $\delta=0$ in both hypotheses. Under A set $\phi=\theta=\gamma$. Under B set $\phi=-\gamma$ and mix uniformly and independently over $\theta=-\alpha$ and $\theta=\alpha-2\gamma$ at each pair. All schedules are admissible. An infimum over deterministic schedules is at most this average. Reflection fixes the A angle and interchanges the two B angles. Even conditional on any past history and the current choice, both controls now give the same corrected law within each source. The controls can be simulated from the observations and the policy's own randomness.

Write $d_z=1+tz$, $r=\cos(\alpha-\gamma)$ and $P_j(z,x)=(d_z+xu_z^j)/4$. Averaging the angles gives

$$
u_z^A=e_A\cos\gamma+t(1+z)\sin\gamma,\qquad
u_z^B=r[e_B\cos\gamma-t(1+z)\sin\gamma].
$$

Interpolate **probabilities** linearly between the two laws over an interval of length $\Delta=e_B-e_A$. The intermediate points need only be valid distributions. With $m_z=(u_z^B-u_z^A)/\Delta$ and $M_z=e_B+t(1+z)\sin\gamma$, each score is $xm_z/(d_z+xu_z)$. Bound its absolute value and second moment by

$$
C_*=\max_z\frac{|m_z|}{d_z-M_z},\qquad
s^2=\sum_z\frac{m_z^2d_z}{2(d_z^2-M_z^2)}.
$$

All denominators stay positive. Apply the [decision-event inequality](event-bound.md#proposition) with $C_*,s,N,\Delta$ to the endpoint problem. This upper bound is independent of $D$ because a zero rotation error is always allowed. It applies to all policies in the stated two-control family. A calibration that enforces one common schedule under both sources can invalidate this converse.

## Where the comparisons change

Of the 88 specified tolerance pairs, 21 establish an advantage, 24 favor ideal XY and **43 remain unresolved**. Here are sufficient phase allowances found by refining the grid. One microdegree is $10^{-6}$ degrees.

| Maximum rotation error | Phase allowance still beating the ideal separable ceiling |
|---:|---:|
| 0° | 1,429 microdegrees |
| 1° | 1,321 microdegrees |
| 2° | 986 microdegrees |
| 2.5° | 720 microdegrees |
| 3° | 381 microdegrees |
| 3.5°, 4°, 5° | This lower bound is inconclusive even at zero phase error. |

At 1,970 microdegrees or more the policy ceiling falls below ideal XY by inclusion of the witness schedules. With phase fixed at zero, the fair and balanced rules certify rotation tolerances of 2.447° and 3.455° respectively. Each guarantee also holds for smaller boxes if one keeps the witnessing rule. The neighboring integer grid points are tested. These are sufficient witnesses. The exact minimax crossing remains unknown.

The [design note](pulse-plan.md) fixed the grid and score before evaluation. The matched-fidelity example and the separate upper bound on every fair threshold are exploratory follow-ups after inspecting that grid. The comparisons are mathematical, with no inference about measured hardware, secret keys or independent peer review.

## Reproduce

Run from the repository root with Python 3.10 or later. Counts in this example are synthetic, ordered by corrected ZZ first, then the other sign. The answer is A.

```sh
python experiments/pulse.py --check
python experiments/pulse.py --matched
python experiments/pulse.py --witnesses
python experiments/pulse.py --rotation-mdeg 3000 --phase-udeg 0 --counts 3320250 3249750 1250250 1179750
python -m unittest discover -s tests -p 'test_pulse.py' -v
```

Use `--fair` with counts only if a fair coin was actually used. Otherwise use the returned `pulse_ppm` before collecting a table. A private draw can be implemented as `secrets.randbelow(1_000_000) < pulse_ppm`. A table alone cannot verify the error bounds or control history.

The calculation uses rational [trigonometric enclosures](axis-drift.md#finite-numerical-bounds) at microdegree resolution, 12-place directed square roots and opposite Taylor bounds on the normal CDF. All comparisons are strict after outward decimal rounding. Install [the research dependencies](../experiments/requirements.txt) for the checks below. They exponentiate the pulse Hamiltonian, trace joint projectors, sample corners and interiors of all 88 boxes and test an adaptive policy on short records. The second command prints the nine-million-pair convolution using the integer lattice and a bounded wraparound tail. Floating point roundoff is outside that tail bound.

```sh
python -m unittest discover -s experiments -p 'test_pulse_study.py' -v
python experiments/test_pulse_study.py
```

[Brown, Harrow and Chuang](https://arxiv.org/abs/quant-ph/0407022) and [Torosov and Vitanov](https://arxiv.org/abs/1904.13168) study compensation with composite pulses. Here each input pair receives at most one pulse. The objective is the probability of a correct binary decision under bounded errors.
