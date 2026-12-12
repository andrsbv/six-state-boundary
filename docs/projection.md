# Can we spend fewer pairs by bounding the margin directly?

**Yes on average for this grid, with substantial exceptions.** The reduction in mean capped cost was 6.46% and 6.49% in the two runs. The [protocol recorded before evaluation](https://github.com/andrsbv/six-state-boundary/blob/339933d19fc7fd333da548c2bf0afdeb2dd1af15/docs/protocol.md) required the lower endpoint of the Monte Carlo interval to exceed 10% in both. **The target was missed.**

Read the [test grid and comparison rules](protocol.md) and [base model](geometry.md). The baseline here uses fixed-look Clopper–Pearson boxes. The original interactive simulator uses a time-uniform mixture. Their intervals and permitted stopping schedules differ.

## Paired data

All three methods received the same observations at the same eleven scheduled sample sizes. Each seed has 32 off-boundary channels and four exact boundary controls, 4,096 trajectories per channel. No observations come from hardware.

| Off-boundary aggregate | Seed 168237 | Seed 954863 |
|---|---:|---:|
| Paired trajectories | 131,072 | 131,072 |
| Exact box, mean pairs | 1,231,933 | 1,232,583 |
| Hoeffding box, mean pairs | 1,590,524 | 1,589,063 |
| Projected, mean pairs | 1,152,411 | 1,152,551 |
| Projected savings vs exact | 6.455% | 6.493% |
| Approx. 95% Monte Carlo interval | 6.353–6.557% | 6.392–6.594% |
| Exact box unresolved | 30,106 | 30,153 |
| Projected unresolved | 26,361 | 26,395 |

Savings equal one minus the ratio of the means. For each method unresolved trajectories cost 3,072,000 pairs. The uncertainty calculation uses the stratified paired [delta-method estimator](matched.md#why-such-a-small-global-gain) across the 32 equally weighted triples. This accounts for random simulation error conditional on these channels. It cannot quantify generalization to different channels.

| Absolute true margin | First run | Replication |
|---|---:|---:|
| 0.0300 | 3.01% | 3.08% |
| 0.0120 | 13.57% | 13.73% |
| 0.0060 | 17.13% | 17.31% |
| 0.0025 | 0.65% | 0.60% |

**A counterexample worth keeping.** At largest error 0.46 and margin +0.03 the candidate used 36.44% more pairs in the first run, 34.77% more in the second. The nonnegative second-order remainder only penalizes the lower endpoint. The scheduled looks also quantize costs. These are plausible explanations, not isolated causal findings. At the smallest absolute margin, most costs hit the cap. A small saving there coexists with fewer unresolved trajectories.

All four exact boundary controls abstained throughout both runs. No wrong strict signs or incompatible checkpoints were observed. Under a continuous model these results do not establish zero risk. The 1% sign-error control below is a separate analytical statement.

[Full first run](../experiments/pilot-data/projection.csv) · [Replication](../experiments/validation-data/projection.csv) · [Groups 1](../experiments/pilot-data/projection-groups.csv) · [Groups 2](../experiments/validation-data/projection-groups.csv)

## Which checkpoint accounts for the overrun?

This is a **post hoc accounting check** on the existing trajectories. It leaves the protocol, sample paths and primary outcome intact. At each checkpoint, count paths where *only* the projection continues and paths where *only* Clopper–Pearson continues. A path that stops exactly at the cap costs the same as one that never stops. The first 3,000 pairs are common to both arms.

For a doubling schedule, each decision to continue after $t$ pairs purchases another $t$. The mean excess cost is exactly

$$
\overline C_{P}-\overline C_{CP}
= \frac{1}{N} \sum_{t < t_{max}} t\,(n_{P\ \mathrm{only}}(t)-n_{CP\ \mathrm{only}}(t)).
$$

At the worst channel ($t_{\mathrm{axis}}=0.46$, $D=+0.03$), **1,107** trajectories in the first run purchased the 48,000 → 96,000 block only under projection. Zero bought it only under CP. That one block accounted for 53,136,000 of 73,521,000 excess pairs (**72.27%**). On replication the counts were 1,069 and zero, accounting for **72.63%** of excess cost. This identifies *where* the expenditure occurs. Establishing how much of it is caused by the remainder bound would require another comparison.

[Inspect all batches](https://andrsbv.github.io/six-state-boundary/?method=projected#study) · [First run](../experiments/pilot-data/projection-steps.csv) · [Replication](../experiments/validation-data/projection-steps.csv)

## Derivation

Use the polynomial $D_i(q)=(1-q_j-q_k)^2-q_i(1-q_i)$ for distinct indices. At a scheduled look take n observations in each basis. Write $x$ for the three sample proportions and $h=x-q$. The expansion is exact.

$$
D_i(x)=D_i(q)+g_i(q)^T h+h_i^2+(h_j+h_k)^2
$$

In order i,j,k the fixed true gradient has components $2q_i-1$, $-2(1-q_j-q_k)$, $-2(1-q_j-q_k)$. Let $K=11$, $\alpha=0.01$ and

$$
r=\sqrt{\log(12K/\alpha)/(2n)}.
$$

1. For each coordinate, two-sided Hoeffding gives a tail bound $2\exp(-2nr^2)$ at radius r.
2. For each true gradient the centered linear sum has independent terms with total squared range $\lVert g_i(q)\rVert_2^2/n$. The same tail bound applies at radius $r\lVert g_i(q)\rVert_2$. A zero gradient is deterministic. This step uses a fixed direction before examining any data.
3. A union bound over six quantities at each of K looks spends at most $\alpha$. No independence across looks is needed. On this joint event the nonnegative remainder is at most $5r^2$.
4. Set $L_i=\max(0,x_i-r)$. Within the half cube, $q_i\ge L_i$ implies $|2q_i-1|\le 1-2L_i$ and similarly for the other entries. An observable upper bound on the linear radius is

$$
w_i=r\sqrt{(1-2L_i)^2+8(1-L_j-L_k)^2}.
$$

The resulting simultaneous bounds on $D=\max_i D_i$ are

$$
\max_i(D_i(x)-w_i)-5r^2 \le D \le \max_i(D_i(x)+w_i).
$$

Bounding the true gradient after the concentration step avoids treating an empirical direction as fixed. The argument uses independent, identically distributed trials within each stream, mutually independent streams, trusted measurements and equal, predeclared sample counts. It does not cover arbitrary counts, drifting channels, post-selection across methods or a composable key guarantee. The implementation abstains on an incompatible box and uses floating point with a 1e-10 decision guard.

## Check the result

```sh
python -m sixstate replay examples/seed-8.csv --method projected
python -m pip install -r experiments/requirements.txt
python scripts/reproduce.py
```

The first command is dependency-free. For that illustrative trace the projected interval first excludes zero at 768,000 pairs. The mixture takes 1,536,000. Picking a policy after seeing the trace has no joint 99% interpretation. The replay reader flags the first incompatible checkpoint as a warning. The study records such looks and continues to the first compatible strict call as specified. None occurred here.

## Prior work and originality

- The [six-state sign criterion](https://arxiv.org/pdf/2612.06566#page=3) comes from Mishra and Senthilkumar. [Sun, Bhatti and Elkouss](https://arxiv.org/abs/2611.37185v2) study the limits of classical postprocessing. Both were recent preprints at the time of the experiment.
- [Kaufmann, Quadeer and Elkouss](https://arxiv.org/abs/2503.11454) compare state estimators. [Cumitini et al.](https://arxiv.org/abs/2601.20761) study anytime-valid tomography, and [Zecchin, Simeone and Ramdas](https://doi.org/10.1038/s41534-026-01420-x) study sequential quantum hypothesis testing. Estimation, sequential tests and uncertainty quantification have substantial prior work.
- This implementation combines an elementary expansion, [Hoeffding's inequality](https://doi.org/10.1080/01621459.1963.10500830) and a fixed-look union bound. The deliverable is the proof under the stated assumptions, independently implemented checks, a reproducible benchmark and a failure case. The literature review was targeted and cannot establish priority. This is an independent exploratory study without peer review.
