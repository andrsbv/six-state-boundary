# What does the mean error identify?

This note re-expresses a published criterion in three coordinates. It uses the six-state Pauli model of [Mishra and Senthilkumar, Corollary 1, Eq. 5](https://arxiv.org/pdf/2612.06566#page=3), a December 2026 preprint. The geometry below follows by substitution and elementary optimization. No claim of priority is made. Check for revisions before citing.

## Assumptions

Take a stationary source of independent copies, trusted matched-basis measurements, a known Pauli frame, and consistent outcome labels (including Y). Let $q=(q_X,q_Y,q_Z)$ be the true error probabilities, each at most $1/2$. A pair here is one matched observation, not a pulse sent through an optical link. Define $S=\sum_i q_i$ and $m=S/3$.

The Bell weights are $p_I=1-S/2$ and $p_i=S/2-q_i$. They sum to one and are nonnegative exactly when $\max_i q_i\le S/2$ in this cube. Also $p_I-p_i=1-q_j-q_k\ge0$ and $p_I+p_i=1-q_i$. So the paper's required largest weight can be chosen as $p_I$.

$$
D_i=(1-q_j-q_k)^2-q_i(1-q_i),\qquad D=\max_i D_i .
$$

Under the cited assumptions, $D>0$ permits a positive asymptotic classical secret-key rate after measurement. Equality belongs to the nonpositive side. The margin gives neither a rate nor a key length. Changing the allowed quantum operations can change the question.

## A complete slice at fixed mean

Subtracting two margins gives $D_i-D_j=(q_i-q_j)(1-2q_k)$. Thus an axis attaining the largest error also attains the largest margin. This is a comparison of signs and margins, not an optimal basis choice for a practical protocol.

Let $t=\max q_i$ and $c=\min(1/2,S/2)$. Every $t\in[m,c]$ is attained by $((S-t)/2,(S-t)/2,t)$. The entire triple lies in the half cube and the triangle inequality holds because $t\le S/2$. The score reduces to

$$
f_S(t)=(1-S+t)^2-t(1-t),\qquad f'_S(t)=1-2S+4t\ge1-2S/3\ge0 .
$$

Hence the **sharp interval** is $[f_S(m), f_S(c)]$. Equal components attain the minimum. The channel $(S-2c,c,c)$ attains the maximum. Both examples have the same mean and the same reference Bell overlap.

| Mean error | Possible signs |
|---|---|
| Below $(5-\sqrt5)/10$ | Positive only |
| At $(5-\sqrt5)/10$ | Zero or positive |
| Strictly between $(5-\sqrt5)/10$ and $1/3$ | Negative, zero and positive |
| At $1/3$ | Negative or zero |
| Above $1/3$ through $1/2$ | Negative only |

Indeed the minimum is $1-5m+5m^2$. For $S\le1$ the maximum is $(1-S/2)(1-S)$, and for $S\ge1$ it is $(1.5-S)^2-1/4$.

The interactive triangle uses barycentric coordinates $w_i\ge0$ summing to one. The affine map $q_i=c-(3c-S)w_i$ spans the whole slice. The simplexes collapse to a point for means zero and one half. In a mixed slice the nonpositive region consists precisely of $w_i\ge(c-t_0)/(3c-S)$ for all three indices, with $f_S(t_0)=0$. Its boundary is drawn analytically. Area on this diagram has **no probabilistic interpretation** without specifying a distribution over channels.

[Distances to the boundary](sensitivity.md) use these slices to find nearest channels with the same mean and without that restriction.

## What counts as evidence?

On the entire half cube each margin is nonincreasing in each coordinate. Given simultaneous intervals $L\le q\le U$, a conservative margin band is $[D(U),D(L)]$. Clip upper bounds at 0.5 and abstain on empty boxes. A physical point exists in a nonempty box exactly when $L_i\le U_j+U_k$ for every i. To see sufficiency, start at U. If its largest component violates the triangle inequality, reduce it to the sum of the other two. This remains above its lower bound.

For one stream of s errors in n trials, the Python core and browser invert

$$
M_n(p)=\frac{B(s+1/2,n-s+1/2)}{\pi p^s(1-p)^{n-s}} .
$$

Under a true Bernoulli probability p, this mixture of likelihood ratios is a nonnegative martingale (a supermartingale at the endpoints). Ville's inequality at 300 and a union bound across three streams give at most 1% probability of a wrong strict sign at any inspection of **one trajectory** under the assumptions. Predictable sampling reveals prefixes. Restarting repeatedly to find a desired result has no such guarantee. See [Howard et al.](https://arxiv.org/abs/1810.08240) and [Kaufmann and Koolen](https://jmlr.org/papers/v22/18-798.html).

The implementation uses floating-point bisection with outer brackets. It declares a strict side only outside ±1e-10 for the count tool. The known-channel display uses a ±1e-12 boundary tolerance. Those are numerical precautions, not formally verified interval arithmetic. An incompatible box means the data cannot support this model at that checkpoint. It does not diagnose a cause.

## Scope

The demonstration has no authentication, key generation, quantum hardware, device model or composable proof for finite keys. Drift, dependence, untrusted devices, coherent attacks or selective reporting can invalidate the calibration argument. Never treat a displayed positive sign as permission to use a key. Related work includes [Sun, Bhatti and Elkouss](https://arxiv.org/abs/2611.37185v2), [Kaufmann, Quadeer and Elkouss](https://arxiv.org/abs/2503.11454) and [Cumitini, Barletta and Simeone](https://arxiv.org/abs/2601.20761).
