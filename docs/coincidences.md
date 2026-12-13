# How much can the coincidence table tell us?

A fixed-table sensitivity analysis for three matched bases. The reference data are four-photon counts published by Lavoie, Kaltenbaek, Piani and Resch. This secondary analysis asks whether a sign survives changes in the assumed relative response of the four cells. **No strict sign survives both interval constructions under the balanced model at a common response bound.** The published experiment addressed a different question, entanglement unlocking.

[Open the audit](https://andrsbv.github.io/six-state-boundary/coincidences.html) · [Counts](../examples/lavoie-2010.csv) · [All numerical results](../experiments/lavoie-sensitivity.csv) · [Core](../sixstate/coincidences.py) · [Independent checks](../experiments/test_optical.py)

## Provenance and conventions

The source is J. Lavoie, R. Kaltenbaek, M. Piani and K. J. Resch, *Experimental bound entanglement in a four-photon state*, [arXiv:1005.1258v2, Table III, p. 9](https://arxiv.org/pdf/1005.1258v2#page=9), with the setup described on pp. 3–5. This is a transcription of the 12 matched entries from the 36 published settings. Each count represents four-fold coincidences. The other 24 settings play no part in this calculation. No per-event observations, time ordering or current calibration logs are inferred. The authors report repeated integrations and use of the polarizing beam splitter outcomes. We have no independent verification of a sampling law for the aggregated data.

The row bit is photon B, the column bit photon D. In each row of the CSV we order the four outcomes as 00, 01, 10, 11. Both stations must use the same labels. The reference is $\Phi^-$, motivated by the reported projection on A and C in the experiment. The reference fixes which parity is called an error. Choosing whichever reference looks best after collecting counts would change the statistical question.

| Basis | Bit labels 0, 1 | Error cells under $\Phi^-$ | Error count | Total |
|---|---|---|---:|---:|
| X | +, − | 00 and 11 | 4,033 | 12,498 |
| Y | R, L | 01 and 10 | 4,487 | 13,027 |
| Z | H, V | 01 and 10 | 4,010 | 13,183 |

The total is 38,708 across the three matched blocks. See [the source table](https://arxiv.org/pdf/1005.1258v2#page=9) to verify cell order. SHA-256 of the LF-terminated CSV is `17aff365d031d36da4e798a279528852e6dc8d18fe1eb272b6d4423941215935`.

## Result and sensitivity to analysis choices

$\Gamma \ge 1$ is an **assumed upper bound** on the largest divided by the smallest effective response in a single basis. It can include exposure, throughput and detection efficiency. Each basis can have a different scale. The data alone cannot identify these factors or establish a defensible bound. A laboratory would supply one from independent calibration. Setting $\Gamma=1.20$ allows at most a 1.20-fold ratio, not ±20 percentage points of QBER.

| Fixed-table method | Constraints | First feasible $\Gamma$ | First $\Gamma$ admitting $D=0$ |
|---|---|---:|---:|
| KL (primary) | Balanced | 1.158188 | 1.174033 |
| Clopper–Pearson (sensitivity) | Balanced | 1.180253 | 1.191785 |
| KL | Pooled | 1.000000 | 1.141247 |
| Clopper–Pearson | Pooled | 1.000000 | 1.154450 |

Values are rounded. For this example the first interval after feasibility is strictly negative until the band touches zero. At $\Gamma=1$, pooling gives a negative KL band, yet the balanced model fails a within-parity check. In Z, just 1,736 of the 4,010 errors were 01. The KL band for this share ends at 0.463352, below one half. There is no unique explanation for the discrepancy.

At $\Gamma=1.17$ the balanced KL band is $[-0.156987,-0.001535]$, while the balanced Clopper–Pearson set is empty. At 1.185 the former includes zero and the latter is negative. At 1.20 both include zero. The narrower binomial intervals also impose tighter symmetry constraints. That explains why a sign can give way to incompatibility. The two strict ranges are disjoint. These are sensitivity thresholds for these **constructed sets**, not estimates of the actual gains or physical phase transitions.

This is a retrospective analysis. The data, models and displayed examples were selected with knowledge of the source. The two interval constructions each use a nominal 1% budget for one fixed table. We do not assign a joint 99% guarantee to choosing between them. The numerical conclusion is to withhold a robust sign. This says nothing against the original tomography result. In particular the overlap with a pure Bell reference here differs from the paper's fidelity to an expected noisy state.

## Reproduce

```sh
python -m sixstate coincidences examples/lavoie-2010.csv --frame phi- --gamma 1.17
python -m unittest discover -s tests -p 'test_coincidences.py'
python -m pip install -r experiments/requirements.txt
python experiments/optical.py
python -m unittest discover -s experiments -p 'test_optical.py'
```

The first command needs Python 3.10+ and no additional packages. Use a fixed table with header `basis,n00,n01,n10,n11`, one row per X, Y and Z in any order. Use unsigned integers and between 1 and 10,000,000 detections per row. The four permitted frames `phi+`, `phi-`, `psi+`, `psi-` have ideal X,Y,Z parities 010, 100, 001, 111 respectively. Raw bit strings, identifying information and key material do not belong here. The CLI also reads `-` from standard input. Its JSON keeps the input, chosen assumptions, intermediate intervals, two physical witnesses when feasible, and search limit. `null` means a threshold was outside the search through 100. A decision of `incompatible` has no usable margin. `undecided` includes the numerical guard around equality.

### Recompute a comparison in another implementation

Use **Open CSV** to load an unquoted comma-separated file (up to 4 KiB) or edit cells locally. Set the correct reference and response ratio explicitly. The example starts at 1.17 to show a disagreement. Those settings persist when loading a new file. The CSV download contains counts only. Use **Download JSON report** to keep all assumptions. The page works entirely offline with the adjacent JavaScript and CSS files. Keep the aggregate table private when needed.

The JavaScript kernel sums binomial masses from the observed count into the decreasing tail. It uses a geometric remainder cutoff and bisection. Python uses SciPy's inverse beta distribution for Clopper–Pearson (CP). The core KL inversion needs neither. This gives two independent numerical paths to the CP bounds.

```sh
python experiments/optical.py --file examples/lavoie-2010.csv --frame phi- --gamma 1.17 > comparison.json
python experiments/optical.py --verify comparison.json
```

The verifier recomputes all four combinations using the embedded counts, frame and gain bound. It checks exact decisions and schema, with absolute and relative tolerances of $10^{-9}$ for floating results. Inputs extremely close to a threshold can cause a disagreement between implementations. Inspect such cases before using the report. This is a consistency check. Anyone can replace both the observations and results, so verify provenance independently against the source CSV. Keep exports local if the counts are sensitive.

## Conditional sampling model

For each basis, assume the four counts are multinomial given their total. One sufficient mechanism is independent Poisson counts at fixed exposures, with mean intensity proportional to ideal probability times cell gain. Conditional on a class count, the count of its first cell is binomial. This follows by factoring the [multinomial likelihood](https://online.stat.psu.edu/stat504/Lesson02). The parity count and the two conditional splits therefore give three binomial bounds per basis. A class with no counts gives the entire interval $[0,1]$ for its split. Aggregates taken under changing conditions, additional filtering, backgrounds, double counting or dependence can invalidate this model. The table cannot rule these out.

For proportion $x=k/n$ we retain $p$ with

$$
n\left[x\log(x/p)+(1-x)\log((1-x)/(1-p))\right]\le \log(18/0.01).
$$

For example, applying Markov's inequality to $\exp(tK)$ with $K\sim\mathrm{Bin}(n,p)$ bounds the upper tail at $x>p$ by $\inf_{t>0}[(1-p+pe^t)e^{-tx}]^n$. Substitution of $e^t=x(1-p)/(p(1-x))$ gives the exponential of minus the left side. Use $t<0$ for the lower tail and limits at endpoints. Each of 18 tails thus costs at most $0.01/18$. Conditioning and then averaging handles random split totals. A union bound needs no independence between the nine statistics. Repeated inspections require a different method. The code uses outer bisection brackets padded by $10^{-12}$. The [alternative](../experiments/optical.py) inverts binomial tails using beta quantiles with the same allocation.

## Projecting the response constraints

Assume a single physical Pauli triple $q$ with components at most 1/2. Under the balanced model the ideal cells in an error class have probabilities $q_i/2,q_i/2$ and the others $(1-q_i)/2,(1-q_i)/2$. Bell-diagonal states have this symmetry. Three matched settings cannot establish Bell diagonality. Assume a common rescaling per basis puts all four gains between 1 and $\Gamma$.

For a conditional split $s$ in a band $[a,b]$, let $d=\max(1/2,a,1-b)$. The two gains are $2As,2A(1-s)$ for average gain $A$. The share nearest 1/2 admits the widest range, so the exact union is

$$
\frac{1}{2(1-d)}\le A\le\frac{\Gamma}{2d},\qquad
\Gamma\ge\frac{d}{1-d}.
$$

For error and correct classes this gives an interval for the gain ratio $r=A_e/A_c$.

$$
r_{\min}=\frac{d_c}{(1-d_e)\Gamma},\qquad
r_{\max}=\frac{\Gamma(1-d_c)}{d_e}.
$$

The observed error probability is $p=rq_i/(1-q_i+rq_i)$. Its inverse $q_i=p/[p+(1-p)r]$ increases in $p$ and decreases in $r$. Pair the lower probability with the upper ratio and conversely, then intersect with the half cube. The pooled comparison discards both split constraints, giving $r\in[1/\Gamma,\Gamma]$ with the same probability band. It is a relaxation. No secret-key theorem for a general, uncharacterized source follows from it.

## Sharp physical endpoints for these boxes

Intersect the resulting box $[L,U]$ with $q_i\le q_j+q_k$. Each polynomial in [the margin](geometry.md) is nonincreasing in every coordinate on the half cube. The componentwise largest physical point is $v_i=\min(U_i,U_j+U_k)$ since at most one upper corner coordinate can violate a triangle inequality. If any $v_i<L_i$, the set is empty. Otherwise $v$ minimizes $D$ and the overlap $1-\sum q_i/2$.

A physical $L$ maximizes both. If $L_i>L_j+L_k$, keep $q_i=L_i$ and increase the other two inside their intervals to sum to $L_i$. Every such point attains the same $D=(1-L_i)(1-2L_i)$ and overlap. Indeed any feasible point has its other two coordinates summing to at least $L_i$, so one can reduce those to this face and reduce the offending coordinate to $L_i$ without increasing any coordinate. This proves attainment and optimality. The feasible set is convex, so every intermediate margin is attained by continuity. Sharpness here is relative to the input box and the stated constraints, not an optimality claim for the statistical procedure.

Feasible sets expand as $\Gamma$ grows. The two thresholds use 52 bisections on $[1,100]$ for nonemptiness and for containment of zero. A strict decision needs clearance above $10^{-10}$. The threshold search uses zero itself. The code uses ordinary double precision.

## What is checked independently?

- [Lattice enumeration](../tests/test_coincidences.py) checks all 3,375 boxes on a five-point grid. Their witnesses can be chosen on the grid.
- [Cell-level linear programs](../experiments/test_optical.py) optimize unnormalized intensities subject to all original conditional inequalities across 250 cases. The programs do not use the gain-ratio formula. Further tests rebuild the four Bell parity vectors from Pauli matrices, sum binomial tail probabilities on a grid, and regenerate the 20 comparison rows.
- These checks assess the derivations and implementation. Neither the choice of sampling model nor a measurement calibration is validated by the tests.

The interpretation of $D$ for a trusted Pauli model relies on [Mishra and Senthilkumar, Corollary 1, Eq. 5](https://arxiv.org/pdf/2612.06566v1#page=3), a preprint. See also [Sun, Bhatti and Elkouss](https://arxiv.org/abs/2611.37185v2) for the symmetric threshold. This software performs no key generation, composable finite-key analysis or device certification. This independent analysis has not been peer reviewed.
