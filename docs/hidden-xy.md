# Two states with the same matched counts

Can a single extra measurement invalidate a positive six-state inference even if each matched table, each single-party distribution and every setting total stay unchanged?

**Yes, in this controlled example.** One of the six controls can require a response tolerance so large that the matched data already admit zero. No choice of the interaction bound in the search then gives a strict joint sign. The example also shows why a failed control cannot identify what went wrong.

[Move the XY slider](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=xy) · [Baseline CSV](../examples/xy-0.csv) · [Perturbed CSV](../examples/xy-5000.csv) · [Threshold table](../experiments/xy-thresholds.csv) · [Independent checks](../experiments/test_xy_study.py)

**Reading the transition.** The one-step change is a property of the expected tables. In a fresh run with a million events per setting and equally likely states, the best rule distinguishes 3921 from 3922 with only 50.0798% accuracy. [See the sampling calculation](resolution.md).

## The physical example

Kaufmann, Quadeer and Elkouss [discuss after Eq. (30)](https://arxiv.org/pdf/2503.11454#page=9) why mismatched Pauli measurements carry no information about which Bell-diagonal state is present. Here we ask what those measurements reveal about **membership in that model**. This example is an independent illustration. Its counts are exact expected values from constructed states, without laboratory data or sampling noise.

Use the usual Pauli matrices and write $XY=X\otimes Y$. Set $I_4$ to the two-qubit identity. Take

$$
\rho(e)=\tfrac14[I_4+0.46(XX-YY+ZZ)+e\,XY],\qquad e=h/250000,\quad h=0,1,\ldots,5000.
$$

The baseline is a mixture of the maximally mixed state and $\Phi^+$. Its smallest eigenvalue is $0.54/4$. The traceless Hermitian perturbation has operator norm $e/4\le0.02/4$. Hence the minimum eigenvalue stays at least $0.52/4$, the trace stays one and both reduced states stay maximally mixed. For $e>0$ the state has an off-diagonal Pauli correlation forbidden in the aligned Bell-diagonal model.

Use bit zero for the +1 eigenvalue. For axes $A,B$ the probability of outcomes $i,j$ follows by tracing against the two local projectors,

$$
P(i,j\mid A,B)=\frac{1+(-1)^{i+j}\operatorname{Tr}[\rho(e)(A\otimes B)]}{4}.
$$

Orthogonality of the Pauli products ensures only XY depends on $e$. For one million events per setting, the matched tables for XX and ZZ are (365000, 135000, 135000, 365000). YY has the opposite parity. The reference frame is fixed at $\Phi^+$, giving the same 27% error in all three axes and a plug-in margin of $1-5(0.27)+5(0.27)^2=0.0145$.

Write $b=250000$. XY has counts $(b+h,b-h,b-h,b+h)$. The remaining five controls have four equal cells. Every row and column total in every setting stays at 500000. Here $h$ counts fixed-margin table steps. One step redistributes two counts.

## Why allowing more interaction can fail

Use the [conditional simultaneous intervals](crossbasis.md#conditional-intervals) with a 1% family risk. Let $K$ bound the residual cross-product ratio of the gains and its reciprocal. At $K=1$ gains separate by row and column. We compare two thresholds.

1. $K_{\rm fit}$ is the first K where the matched projection exists and every informative control fits. Here it is the larger of 1 and the lower odds endpoint for XY.
2. $K_0$ is the first K where the matched projection contains zero. Here all three oriented odds intervals agree and the equal-error corner is physical. With $L$ their shared lower endpoint and $q_*=(5-\sqrt5)/10$, solve $1/(1+\sqrt{L/K_0})=q_*$ to obtain $K_0=L(q_*/(1-q_*))^2$.

When $K_{\rm fit}\ge K_0$ the two requirements cannot both support a strict sign. Larger K only expands the matched set. This conclusion concerns inference **inside the stated model**. Applying its asymptotic criterion directly to a non-Bell-diagonal state would be unjustified.

| h | XY correlation | First joint fit | Result at K = 1 | At first fit |
|---:|---:|---:|---|---|
| 0 | 0 | 1 | Positive | Positive |
| 815 | 0.003260 | 1 | Positive | Positive |
| 816 | 0.003264 | 1.000004941 | Incompatible | Positive |
| 3921 | 0.015684 | 1.050943794 | Incompatible | Positive |
| 3922 | 0.015688 | 1.050960613 | Incompatible | Undecided |
| 5000 | 0.020000 | 1.069249680 | Incompatible | Undecided |

For nine slots, the matched interval at K = 1 is [+0.011174, +0.017838] throughout. $K_0$ is about 1.050959341. The software uses a $10^{-10}$ guard around zero. Both the exact-zero crossing in floating arithmetic and the guarded crossing give the same first integer step here. At h = 3921 the positive window has width only about 0.0000155. Its existence cannot justify a particular calibration.

Changing to 18 slots delays the first conflict at K = 1 from 816 to 864 steps, yet brings the loss of every strict fit **forward** from 3922 to 3916. Wider control intervals accept more tables while wider matched intervals admit zero sooner. This is a sensitivity comparison on the same deterministic tables. It does not estimate power or a false-alarm rate.

## A second explanation produces identical observations

Keep the source at $\rho(0)$ and change the four effective gains of XY to $(1+e,1-e,1-e,1+e)$. Leave the other settings unchanged. After normalization the nine distributions equal those of $\rho(e)$ with equal response. Multiplying the four gains by a common positive constant has no effect. Their cross-product ratio is $((1+e)/(1-e))^2$, about 1.08330 at $e=0.02$. This generating ratio differs from the data-derived compatibility threshold. No statistic of these aggregate counts can distinguish the two specified explanations under the same sampling law. Separate calibration information is required.

## Reproduction

```sh
python -m sixstate crosscheck examples/xy-0.csv --frame phi+
python -m sixstate crosscheck examples/xy-5000.csv --frame phi+ > xy.json
python -m sixstate verify-crosscheck xy.json --input examples/xy-5000.csv --frame phi+ --family 9 --k 1
python experiments/xy_study.py
python -m pip install -r experiments/requirements.txt
python -m unittest discover -s experiments -p 'test_xy_study.py' -v
```

The study checks both input files and twelve rows of results. Its optional `--write` flag regenerates them. The tests construct both complex density matrices and Born probabilities, check the alternative gain explanation and find both integer thresholds by summing all 500001 possible upper-left counts. A separate root solver uses the analytic $K_0$. The production implementation uses adjacent-mass ratios, binary searches and a numerical guard. A successful replay only verifies internal arithmetic. This demonstration makes no claim about finite keys, real devices or the prevalence of the effect.
