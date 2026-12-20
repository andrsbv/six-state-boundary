# When the other six settings disagree

Consider nine pairs of Pauli measurements. Three matched settings estimate a six-state margin. The same model predicts a unit odds ratio in each of the six remaining settings when response gains factor. Do the observed counts support that prediction?

**Both source tables flag a conflict at the planned setting.** Waterloo has a negative matched margin but one of six controls conflicts. Toronto gives a positive matched margin but all five readable controls conflict. One more control has ambiguous labels. Neither table receives a joint sign at the primary setting. The Waterloo result is sensitive to multiplicity.

[Three-page technical note (PDF)](basis-checks.pdf) · [Interactive figure](https://andrsbv.github.io/six-state-boundary/crossbasis.html) · [Plan and inputs at commit 71f0510](https://github.com/andrsbv/six-state-boundary/blob/71f05102dbc7f568b9bdb644c7a68d81f5127058/docs/basis-plan.md) · [All intervals](../experiments/cross-basis/settings.csv) · [Decisions](../experiments/cross-basis/decisions.csv) · [Matched comparison](../experiments/cross-basis/matched.csv)

[Compare marginal shares across settings](marginals.md) for a separate check on the same observations.

## Two different questions

First, repeat the earlier [bounded cell response analysis](coincidences.md) on both tables, keeping only XX, YY and ZZ. The two methods use the same observations and different interval constructions. For the balanced model each row lists the first feasible response ratio $\Gamma$ and the first ratio admitting $D=0$. Between the two values the model has a strict sign, up to numerical tolerance.

| Source | KL | Clopper–Pearson | Do the strict ranges intersect? |
|---|---|---|---|
| Waterloo | 1.15819 to 1.17403 | 1.18025 to 1.19179 | No |
| Toronto | 1.35133 to 10.24913 | 1.35562 to 10.39343 | Yes, positive |

The Waterloo pattern **does not generalize to this second table**. The overlap in Toronto only concerns matched settings. It cannot establish that an actual instrument has gains in that range.

Second, drop the bound on individual gains and ask whether row and column gains alone can explain the association within each 2 × 2 table. This is a different model. $K$ bounds the residual **cross-product ratio** of gains, while $\Gamma$ bounds the ratio of the largest to smallest cell gains. A bound $\Gamma$ ensures that $K=\Gamma^2$ suffices. The reverse implication fails. Do not convert the sensitivity thresholds into estimates of detector calibration.

## Data and result

- **Waterloo**. [Lavoie et al., Table III](https://arxiv.org/pdf/1005.1258#page=9) gives four-fold photon coincidences in an entanglement-unlocking experiment. We use all nine blocks, totaling 116,942 events. The three matched blocks contain 38,708. The reference is $\Phi^-$.
- **Toronto**. [Adamson, Table 2.1](https://central.bac-lac.gc.ca/.item?app=Library&id=TC-OTU-24293&oclc_number=1032959836&op=pdf#page=50) gives two-photon coincidence counts. Eight readable blocks total 1,237,087 events, with 459,640 matched. We use the printed counts and a $\Phi^+$ reference. The accessible text repeats LH in the YZ block. The order of labels for the second Y analyzer also differs from our bit order. [The selection record](basis-plan.md) documents the exclusion, column swaps and disagreement between counts and printed frequencies. Verify the source before reusing this example.

The two sources are different state preparations, neither a six-state key-generation trial. The analysis uses reported aggregates. We did not operate the equipment or independently establish the sampling law. These checks apply to the secondary model here. They do not challenge the papers' tomography conclusions or identify a hardware fault.

| Source | K | Matched interval for D | Conflicting controls | Joint result |
|---|---:|---|---|---|
| Waterloo | 1 | [−0.10873, −0.05991] | YZ | Incompatible |
| Waterloo | 1.10 | [−0.12598, −0.03997] | none | Negative |
| Waterloo | 1.50 | [−0.17557, +0.02861] | none | Undecided |
| Toronto | 1 | [+0.77736, +0.79221] | XY, XZ, YX, ZX, ZY | Incompatible |
| Toronto | 1.25 | [+0.75434, +0.81206] | XZ, ZX | Incompatible |
| Toronto | 2 | [+0.69919, +0.84841] | none | Incomplete |

At Waterloo, all observed controls first fit at $K\approx1.003618$ and the matched projection first reaches zero near $K=1.321546$. At Toronto the respective numbers are 1.855452 and 81.600045. There is no unqualified sign for Toronto even at the most permissive setting. Allowing an interaction after seeing these results is a sensitivity exercise. It cannot repair missing observations or justify the chosen interaction bound.

### Additional check after looking at the results

The primary analysis reserves 1% for nine intervals per source, even when YZ is absent. We also tried one budget for both sources together, reserving all 18 positions. This **post hoc** sensitivity is reported separately. For Waterloo YZ the interval changes from [1.003618, 1.259648] to [0.996976, 1.268049]. The doubled smaller inclusive tail at odds one is 0.00076540. Multiplication by nine gives 0.00689 and by 18 gives 0.01378. The flag disappears with the wider intervals. All five Toronto flags persist. Failure to reject at a different allocation is not evidence of factorization.

### How far is a flag from changing?

A second **post hoc** view expresses the very same conditional check in integer counts. Hold both row and column totals fixed. A shift of $h$ in the first cell changes the four counts by $(h,-h,-h,h)$. Among feasible tables, find the nearest first count compatible with the assumed odds range. This gives a distance in table steps. A step redistributes two counts and preserves all margins. It need not correspond to any operation on individual records.

For Waterloo YZ at $K=1$ and $m=9$, the observed counts are (3560, 3207, 3266, 3308). The first cell must lie between 3368 and 3556 to avoid a conflict. The nearest non-rejected table is (3556, 3211, 3270, 3304), four steps away. In Toronto the corresponding distances range from 511 steps at YX to 5813 at ZX. Counts and integration conditions differ. These distances do not rank instruments.

For an upper-left count $x$, the acceptance window for $[1/K,K]$ requires both $P_{1/K}(X\le x)\ge t$ and $P_K(X\ge x)\ge t$, with $t=0.01/(2m)$. Stochastic ordering makes the left-tail inequality easiest at the lower odds limit and the right-tail inequality easiest at the upper limit. Equivalently, the two inequalities say that the equal-tail interval intersects the assumed odds range. At a discrete equality we include the endpoint. The [110 windows](../experiments/cross-basis/windows.csv) use binary search over integer counts and are checked by independently normalizing full distributions at both limits. These hypothetical tables are never used in the inference.

## Derivation

Use a trusted reference frame, one stationary Bell-diagonal state and identical axis labeling. Let the ideal cell probabilities for a setting be $\pi_{ij}$, where $i,j$ are outcome bits. Conditional on its total each setting has a multinomial count law with cell probabilities proportional to $\pi_{ij}g_{ij}$ for positive effective gains. Independent Poisson counts with fixed exposure are one sufficient mechanism. Assume nothing about equality of gains across settings.

When $g_{ij}=u_i v_j$, the gain factors cancel in the odds ratio. For sensitivity, allow a separate residual $\lambda=g_{00}g_{11}/(g_{01}g_{10})\in[1/K,K]$ in each setting. The observed odds parameter is then

$$
\theta=\lambda\frac{\pi_{00}\pi_{11}}{\pi_{01}\pi_{10}}.
$$

For a mismatched pair, the ideal probabilities are all $1/4$ under the stated assumptions. See the paragraph before [Mishra and Senthilkumar, Corollary 1](https://arxiv.org/pdf/2612.06566v1#page=3). Thus a necessary condition is $\theta\in[1/K,K]$. For matched settings exchange columns if necessary to put the ideal correct outcomes on the diagonal. The ideal diagonal cells are $(1-q)/2$ each and the two others $q/2$ each. The reciprocal interaction has the same bounds. A confidence interval $[L,U]$ for the oriented odds parameter implies

$$
q\in\left[\frac{1}{1+\sqrt{UK}},\frac{1}{1+\sqrt{L/K}}\right]\cap[0,1/2].
$$

Infinite endpoints use the corresponding limits. The three error intervals are intersected with the Pauli triangle inequalities. The [physical extrema construction](coincidences.md#sharp-physical-endpoints-for-these-boxes) gives two witnesses for the matched margin. They are assessed even when the controls preclude a joint sign.

### Conditional intervals

For a table with total $n$, first row total $r$, first column total $s$ and upper-left count $X$, conditioning on those margins yields [Fisher's noncentral hypergeometric law](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.nchypergeom_fisher.html).

$$
P_\theta(X=x\mid r,s,n)\propto
\binom{r}{x}\binom{n-r}{s-x}\theta^x,\qquad
\max(0,r+s-n)\le x\le\min(r,s).
$$

This follows by substituting the margins in the multinomial mass function. The conditional likelihood ratio between two ordered odds parameters increases in $x$. Invert the inclusive right tail to get the lower endpoint and the inclusive left tail to get the upper endpoint, each at $0.01/(2m)$ for $m=9$ or $18$. The second inversion can use the reciprocal lower bound after swapping columns. With no variation the set is the whole half-line. The limits also cover structural zeros at the endpoints. This is a central equal-tail construction. A probability-ordered Fisher test can give a different two-sided result, as discussed by [Fay (2010)](https://doi.org/10.1093/biostatistics/kxp050).

For any fixed margins the rejection probability of each inclusive tail is bounded by its allocation. Average over margins and apply a union bound over the designated family. Under the sampling model the intervals cover all corresponding true odds simultaneously with probability at least 0.99 in exact arithmetic. The cross-setting projection uses that same event. It supplies no joint guarantee for choosing a method or frame after seeing counts. A true value of $K$ must be justified separately. Correlated integrations, basis misalignment, backgrounds and source changes can invalidate the interpretation.

### Numerical checks

[The implementation](../sixstate/crossbasis.py) finds a mode by binary search. The adjacent mass ratio is $(r-x)(s-x)\theta/[(x+1)(n-r-s+x+1)]$. Summation proceeds in both directions with mode mass one. Each omitted mass is at most $10^{-25}$ with at most ten million terms per side. The bound refers to truncation, not all rounding errors. Log-odds bisection uses 52 steps on $[-60,60]$. At the low end each successive ratio is bounded by $10^{14}e^{-60}$, making any nontrivial right tail smaller than the allocated probability. Column exchange gives the high-end argument. We pad the lower log endpoint outward by $10^{-12}$ and use a $10^{-10}$ margin guard.

**Endpoint correction in 0.6.1.** Earlier reports could disagree with themselves at the unrounded `min_k`. For Waterloo YZ at nine slots, they accepted the observed 3560 at that K but ended the count window at 3559. The interval used the outward log-odds padding while the count search used the raw tail. The search now uses the same padded lower limit in either orientation at a close call. For $p=P(X\ge a)$, the derivative of $\log p$ in log odds is $E[X\mid X\ge a]-E[X]$, bounded by the support width. Over the padding plus one bisection step, the change in log probability is at most $10^7(10^{-12}+120/2^{52})<1.1\times10^{-5}$. Within a relative band of $2\times10^{-5}$ around the tail allocation we recompute the limit. This avoids an extra inversion for most counts. The verifier still reads earlier versions but rejects inconsistent integer windows. Regenerate affected reports from the original counts.

A [second implementation](../experiments/test_basis_study.py) evaluates every possible count with log factorials, then uses Brent's method to check all 34 nonmissing intervals for the two allocations. Other checks compare SciPy on small tables and enumerate [exact rational tail probabilities](../tests/test_crossbasis.py). These checks cover software and arithmetic. The original data are not independently verified.

## Reproduction

```sh
python -m sixstate crosscheck examples/waterloo.csv --frame phi-
python -m sixstate crosscheck examples/toronto.csv --frame phi+ --k 2
python -m sixstate crosscheck examples/waterloo.csv --frame phi- --family 18
python -m unittest discover -s tests
python -m pip install -r experiments/requirements.txt
python experiments/basis_study.py
python -m unittest discover -s experiments -p 'test_basis_study.py'
```

The first commands use only Python 3.10+ and the checkout. Supply one aggregate CSV or standard input (`-`), preselect the reference and specify the interaction assumption. Required header is `setting,n00,n01,n10,n11`. Each ordered axis pair occurs at most once. XX, YY, ZZ are mandatory. Each supplied row needs 1 to 10,000,000 events in total. Missing controls remain missing. Never supply raw bits, keys or identifiers.

Read the top-level `decision` first. A conflicting control or impossible physical fit yields `incompatible`. Missing settings or fixed margins with no variation yield `incomplete` if there is no conflict. Otherwise the matched decision propagates, including `undecided`. The separate `matched.decision` always ignores control failures. An unbounded upper odds limit is encoded as `null`. Thresholds outside the search through 100 are also `null`. The study command checks its four tables by default. To write fresh copies, pass `--out PATH`.

### Is there a K that allows a conclusion?

The `sensitivity` block checks the full supported range $1\le K\le100$, independently of the chosen K. Increasing K expands every matched interval, leaves the Pauli constraints fixed and relaxes each control. A physical intersection, once nonempty, stays nonempty. Its continuous margin image is an interval because the feasible region is convex. That image can only expand. A strict sign can therefore disappear, but it cannot change directly into the opposite strict sign.

- `first_physical_match` is the first K at which a physical matched triple exists.
- `first_joint_fit` is the maximum of that threshold and all control requirements. Missing or uninformative rows suppress it. A value outside the search also yields `null`.
- `first_undecided_matched` is the first K at which the matched interval reaches the numerical guard around zero. The separate `first_zero_matched` ignores the guard.
- `at_joint_fit` gives the sign at the first joint fit. If this is `undecided` then every complete compatible fit in the search is also undecided. Otherwise the strict sign lasts until the guard is reached. `incomplete` and `outside_search` describe unavailable fits.

Each numerical search retains the feasible side after 52 bisections. A threshold is approximate. Near a reported endpoint re-evaluate the unrounded K. This diagnostic cannot calibrate a device or authorize changing a prespecified K.

The [controlled XY example](hidden-xy.md) gives two physical states with identical matched counts and shows where every compatible fit loses its sign.

### Verify a saved result

```sh
python -m sixstate crosscheck examples/waterloo.csv --frame phi- > report.json
python -m sixstate verify-crosscheck report.json --input examples/waterloo.csv --frame phi- --k 1 --family 9
```

The verifier recomputes the result from embedded counts. With `--input` it also compares every count against a separate CSV, independent of row order. Supply the three optional parameters to require the intended assumptions. It rejects duplicate JSON keys, additional or missing fields, changes in discrete values and floating differences beyond relative tolerance $10^{-10}$ and absolute tolerance $10^{-12}$. Reports are limited to 65,536 characters. The previous 0.5.0 layout can be checked without the new sensitivity block. A consistent report can describe incompatible data. Keep the original source separately. Recalculation alone cannot authenticate it.

### Rebuild the figure and technical note

The [interactive analysis](https://andrsbv.github.io/six-state-boundary/crossbasis.html) recomputes each displayed table in JavaScript. The Waterloo magnification uses two limits from the frozen results. Open `docs/crossbasis.html` beside its assets for offline use. The automated browser tests check all four viewport widths and fail on outbound HTTP requests. [Node checks](../tests/test_browser_crosscheck.py) replay browser arithmetic against Python, including all published cases, synthetic transitions and sparse tables.

[Analyze your own counts](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=local) by selecting the intended Bell frame and opening or pasting a UTF-8 CSV up to 4 KiB. Use the column order `setting,n00,n01,n10,n11`. Each row is one measurement block. Only simple decimal fields, optional surrounding double quotes and one record per line are supported. The browser preserves the orientation of the original bits. Choose the family and K according to your analysis plan. The K presets are shortcuts. You can also enter a decimal value from 1 to 100. Missing or uninformative rows withhold a complete sign.

The app runs in memory. A local view has no share link. Reloading the page does not restore imported counts. Both the normalized CSV and JSON report include all counts. The export command assumes the two downloads keep their suggested filenames. The first command reproduces a table from the repository when available. The second verifies the downloaded files together. The two published datasets and the synthetic XY example have shareable parameter links.

The bundled examples are generated from the four CSV tables and their exact inputs. The PDF is vector text and line art generated from the checked study tables. From the repository root, check the figure with `python scripts/assets.py --check`. To rebuild it run the same command without `--check`.

```sh
python -m pip install reportlab==4.4.9
python scripts/paper.py --check
```

Omit `--check` to regenerate the PDF. The versioned [analysis code and data](https://github.com/andrsbv/six-state-boundary/tree/bd1ac12c0e3103d62d385190e4969e6af7dc3fc4) are linked in the PDF footer.

Independent retrospective analysis without peer review. Every sign concerns an asymptotic model. No result certifies a finite key.
