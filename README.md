# Six-State Boundary

[**Open the optical bench**](https://andrsbv.github.io/six-state-boundary/)  |  [Español](https://andrsbv.github.io/six-state-boundary/?lang=es)  |  [Derivation and scope](docs/bench.md)

Two quantum channels have **28% mean error** and **0.58 Bell fidelity**. One permits a positive asymptotic classical secret-key rate under the six-state model. The other rules it out. Turn the dial to find where the margin changes sign.

- [Start on the boundary](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge). Step to 1.68 or 1.69 percentage points and watch the sign change.
- [Test the effect of rounding](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=1.69&tol=0.005#precision). At 1.69 pp the nominal margin is positive. Allow each control to vary by half a hundredth of a point and both signs become possible. [Check the endpoints](docs/bench.md#when-the-displayed-precision-matters).
- [Try the inverse problem](https://andrsbv.github.io/six-state-boundary/?avg=31&shift=2). The crossing lies beyond the end of the dial. Choose **Set critical mean** to land on it without moving the dial.
- Open **View math** to export the sweep, or **Compare in atlas** to keep the exact channel and a reference. The atlas covers every physical error triple in the modeled slice.

**[Open the channel atlas](https://andrsbv.github.io/six-state-boundary/atlas.html?seed=8)**  ·  [Abrir en español](https://andrsbv.github.io/six-state-boundary/atlas.html?lang=es&seed=8)  ·  [Analyze a CSV offline](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=local)  ·  [Derivation](docs/geometry.md)  ·  [Margin study](docs/projection.md)  ·  [Verification](https://github.com/andrsbv/six-state-boundary/actions/workflows/verify.yml)

[![At mean error 28%, the symmetric channel has margin −0.008. Moving five percentage points from X to Z gives +0.019.](docs/slice.svg)](https://andrsbv.github.io/six-state-boundary/atlas.html?seed=8)

[**Inspect the 36-channel cost map**](https://andrsbv.github.io/six-state-boundary/?method=projected#study) · Start at the largest cost overrun. Select any cell, open it in the atlas, then simulate a fresh trace. Switch between the mixture and the projected band with the same seed. The study uses a separate Clopper–Pearson baseline.

[**Open a paired comparison**](https://andrsbv.github.io/six-state-boundary/?pin=0.23,0.28,0.33&seed=8) · The circle is A and the square is the reference B. Swap them to reverse the change in margin from −0.027 to +0.027. When the means differ, the atlas keeps the numerical differences and hides the reference marker. **Copy comparison** includes the two channels, zoom settings, seed, language and simulation method in the URL. Simulation progress resets on opening the link. Clear the pin to share just the current channel.

## How much weight flips the pooled association?

[**Move one unit of weight**](https://andrsbv.github.io/six-state-boundary/weights.html?source=illinois&give=YX&take=ZY&k=1591) · [Probar en español](https://andrsbv.github.io/six-state-boundary/weights.html?lang=es) · [Method and limits](docs/weights.md) · [80 directions](experiments/pooling/weights.csv)

In the adjusted Illinois table, moving **1,591** units of weight from YX to ZY leaves the pooled association negative. Press **+** once to make it positive. The total weight and all within-pair frequencies stay fixed. This sensitivity test explores hypothetical weights for three optical tables.

## What changes when an axis label disappears?

[**Compare the same 475,705 counts**](https://andrsbv.github.io/six-state-boundary/pooling.html) · [Probar en español](https://andrsbv.github.io/six-state-boundary/pooling.html?lang=es) · [Method and counterexamples](docs/pooling.md) · [All 192 labelings](experiments/pooling/codes.csv)

In the adjusted Illinois data, [swap 0 and 1 on station A’s Y axis](https://andrsbv.github.io/six-state-boundary/pooling.html?source=illinois&code=010000). Pooled mutual information rises from **0.2103 to 773.5763 microbits per count**. Keeping the axis pairs separate gives **1,664.2679** under every labeling. Try all six switches or remove one measurement. The comparison describes how data are grouped.

## Which measurements change the picture?

[**Compare three optical tables**](https://andrsbv.github.io/six-state-boundary/residuals.html) · [Probar en español](https://andrsbv.github.io/six-state-boundary/residuals.html?lang=es) · [Method and controls](docs/residuals.md) · [Exact results](experiments/residuals/summary.csv)

In the Toronto transcription, station B accounts for **43.84%** of the discrepancy from equal outcome probabilities. [Remove the ZY measurement](https://andrsbv.github.io/six-state-boundary/residuals.html?source=toronto&omit=ZY) and parity takes the lead at **41.67%**. Switch to a separate total for each row and the reversal persists. The missing YZ measurement stays blank.

The experiment splits each score into four exact terms. It checks 624 small count tables, 136 cases with explicit projectors and the scoring helper in [KwiatLab PR 90](https://github.com/KwiatLab/Quantum-Tomography/pull/90).

## Can a broken file return the right counts?

[**Swap two photon counts**](https://andrsbv.github.io/six-state-boundary/detectors.html?mode=duplicate) · [Probar en español](https://andrsbv.github.io/six-state-boundary/detectors.html?mode=duplicate&lang=es) · [Check a file offline](docs/detectors.md#inspect-a-fixture-offline) · [Reproduce the experiment](docs/detectors.md#checking-for-duplicate-detector-ids)

Two outcomes claim the same detector pair. In **1,296 of 5,184** deliberately malformed trials the importer still returned the expected counts. Swapping just the tied rows changed the result in **2,592 of 2,592** paired comparisons. The [proposed check](https://github.com/KwiatLab/Quantum-Tomography/pull/91) rejected every duplicated pair and preserved all 432 controls. This test measures imports before fitting.

### Should the order of a JSON file change a tomography fit?

[Replay the detector order](https://andrsbv.github.io/six-state-boundary/detectors.html) · [Reproduce the KwiatLab comparison](docs/detectors.md) · [Export a two-detector file](sixstate/detectors.py)

Two published tables, 24 outcome orders and 32 whole-file shuffles per table. The earlier importer changed the fit beyond a 0.0001 tolerance in 104 of 112 cases. The detector sort merged in [KwiatLab PR 71](https://github.com/KwiatLab/Quantum-Tomography/pull/71) preserved all 112.

## Two pulses with identical fidelity. Which one would you use?

[**Compare the pulses**](https://andrsbv.github.io/six-state-boundary/pulse.html) · [Probar en español](https://andrsbv.github.io/six-state-boundary/pulse.html?lang=es) · [Explore both errors together](https://andrsbv.github.io/six-state-boundary/pulse.html?d=3000&g=500#map)

Turn a qubit **0.004° too far** or tilt the rotation axis **0.002°**. Both pulses have exactly the same average gate fidelity. In the first case a joint measurement guarantees at least **69.4892%** correct source identifications. In the second, even the best allowed control policy guarantees at most **68.6405%**, below ideal XY alone.

Move the slider to see where the comparison becomes uncertain. Then try the map at **3° rotation error and zero axis error**. Changing the pulse probability from 50% to **50.0317%** improves the worst-case guarantee by over **0.55 percentage points** against any threshold on the same score.

These are theoretical bounds for nine million independent pairs, equal priors, up to 3° analyzer drift and separate worst-case error schedules fixed before private draws. Of 88 tolerance pairs, 43 remain unresolved.

[Derivation and scope](docs/pulse.md) · [Study design](docs/pulse-plan.md) · [All 88 cases](experiments/pulse.csv) · [Run the decoder](docs/pulse.md#reproduce) · [Independent checks](experiments/test_pulse_study.py)

## How far can an analyzer drift?

[**Explore the calibration map**](https://andrsbv.github.io/six-state-boundary/axis.html) · [Abrir en español](https://andrsbv.github.io/six-state-boundary/axis.html?lang=es) · [Inspect an unresolved angle](https://andrsbv.github.io/six-state-boundary/axis.html?mdeg=3850&zoom=1)

A **0.011°** tolerance is enough to push the best guaranteed accuracy of the fixed joint analyzer below ideal XY. Add a private coin and a trusted local Pauli Y operation. With exactly the same nine million pairs, even a **3°** tolerance leaves the optimal guaranteed accuracy between **69.4956% and 69.5953%**, above the **68.7496%** ideal adaptive separable ceiling.

The comparison uses indices 3881 and 3962 with equal priors. The axis error can vary from pair to pair and the two sources can have different worst schedules. The device cannot react to the private coin. At **11.606°** the worst cases become indistinguishable for this analyzer, regardless of sample size.

[Derivation and limitations](docs/axis-drift.md) · [18 calibration comparisons](experiments/axis-drift.csv) · [Evaluate another angle](experiments/axis_drift.py) · [Matrix and tail checks](experiments/test_axis_study.py)

## Can a measurement that tells you nothing on its own help?

[**Try the two-parity comparison**](https://andrsbv.github.io/six-state-boundary/parity.html) · [Abrir en español](https://andrsbv.github.io/six-state-boundary/parity.html?lang=es) · [Measurement and proof](docs/parity.md) · [Sharper bound](docs/event-bound.md) · [72 cases](experiments/parity.csv)

ZZ has exactly the same distribution for two possible sources. Read it alongside XY on each pair, and it tells you **which XY outcomes deserve more weight**. At nine million independent pairs and equal prior odds, the two states 81 steps apart give the following comparison.

| Measurement | Probability of identifying the source |
|---|---:|
| XY on every pair | 68.6538% |
| Any adaptive separable measurement per pair, classical memory only | ≤ 68.7496% |
| Joint XY and ZZ on every pair | 70.7669% |

**Try flipping 25% of the ZZ signs.** The original bound leaves the comparison open. Switch to the sharper bound and the same rule clears it. At 50% flips, XY alone wins against this rule. [Try just one step](https://andrsbv.github.io/six-state-boundary/parity.html?gap=1) and even the joint rule succeeds only 50.2692% of the time.

These are calculated probabilities for known two-qubit alternatives. The ceiling covers finite-outcome separable measurements chosen using the entire previous classical record. Measuring both parities requires joint access to the two qubits. The result concerns source identification and gives no key-security guarantee.

### What if the lab only knows an error budget?

[**Try the four-count decoder**](https://andrsbv.github.io/six-state-boundary/parity.html#bursts) · [Probar en español](https://andrsbv.github.io/six-state-boundary/parity.html?lang=es#bursts) · [Proof and counterexample](docs/robust-parity.md) · [18 comparisons](experiments/robust-parity.csv) · [Run the decision](experiments/robust_parity.py)

A second decoder uses every pair and needs just four counts. For the same 81-step example, it guarantees **at least 69.0991%** even if the entire ZZ record flips on one run in four. The expected flip fraction must stay at or below 25% and the error pattern must be independent of the ideal outcomes. Make the errors depend on what was measured and **18.4481%** can already drive the rule down to **at most 50.0012%**. The proof and a numerical check cover both cases.

## Can one table step change a conclusion?

[**Start at 3,921 steps**](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=xy&h=3921&k=1.05095) · [Abrir en español](https://andrsbv.github.io/six-state-boundary/crossbasis.html?lang=es&source=xy&h=3921&k=1.05095)

Choose **3,922**. One table step adds one count to each diagonal cell in XY and subtracts one from each off-diagonal cell. It preserves the totals. Watch the joint result change while the matched margin stays fixed. The example uses expected counts from two physical states and their interpolations. The bound K = 1.05095 is chosen to illustrate the transition.

In a [controlled example](docs/hidden-xy.md) the three matched tables stay fixed at 27% error and the single-qubit outcomes remain balanced. Change only the XY correlation from 0 to 0.02. The gain tolerance needed to explain that control rises beyond the point where the matched data admit zero. **Every compatible fit now leaves the sign unresolved.** A different source with a different response can produce exactly the same nine distributions.

[Baseline counts](examples/xy-0.csv) · [Perturbed counts](examples/xy-5000.csv) · [Integer thresholds](experiments/xy-thresholds.csv) · [Matrix and probability checks](experiments/test_xy_study.py)

## Can a fresh run tell the states apart?

The expected XY agreement counts differ by **two**. The standard deviation is about **500**. With one million copies per setting and equal priors, the best rule identifies the state **50.0798%** of the time. Allowing an arbitrary joint measurement on all nine million independent copies still puts the optimum below **50.338%** for this pair. The second result is an exploratory upper bound.

[**Compare the two distributions**](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=xy&h=3921&k=1.05095#resolution) · [Comparar en español](https://andrsbv.github.io/six-state-boundary/crossbasis.html?lang=es&source=xy&h=3921&k=1.05095#resolution) · [Review guide](REVIEW.md) · [Sampling study and quantum bound](docs/resolution.md) · [Plan](docs/detection-plan.md) · [Machine-readable results](experiments/detection-data)

From a checkout, run `python scripts/review.py`. It uses only Python 3.10+ and checks the probability bounds with integer arithmetic.

## Bring your own measurements

[**Open a CSV**](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=local) · [Analizar mis datos](https://andrsbv.github.io/six-state-boundary/crossbasis.html?lang=es&source=local) · [Input format and assumptions](docs/crossbasis.md#reproduction)

1. Choose the reference you used in your experiment. Load a table of aggregate counts, or try the built-in Φ+ example.
2. Inspect the controls. A missing or uninformative setting prevents a complete sign. Choose K and the comparison family independently of the data.
3. Save both files. With the Python package installed, verify the report from the directory containing the downloads.

```sh
six-state verify-crosscheck crosscheck.json --input crosscheck.csv
```

The [verifier](docs/crossbasis.md#verify-a-saved-result) can also require your original frame, K and comparison family. Both downloads contain the full counts. The browser keeps imported data out of shared links and runs locally from a checkout of `docs/`.

## Does a local outcome change when the other analyzer moves?

[**Compare the recorded shares**](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=toronto#marginals) · [En español](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=toronto&lang=es#marginals) · [Plan, results and limits](docs/marginals.md)

Hold one analyzer fixed and change its partner's basis. The six informative Waterloo intervals include equal odds. All four informative Toronto intervals exclude equal odds under the stated sampling assumptions. Two Toronto contrasts cannot be calculated. These are checks on recorded coincidences. They cannot show physical signaling.

Run `python -m sixstate marginals examples/toronto.csv` to reproduce the comparison or use your own aggregate CSV. The [reference tables](experiments/cross-basis/marginals.csv) include missing rows. A separate [SciPy regression case and proposed patch](experiments/upstream/README.md) cover large synthetic counts.

## Can the other six settings overturn the conclusion?

[**Inspect the six controls**](https://andrsbv.github.io/six-state-boundary/crossbasis.html) · [Abrir en español](https://andrsbv.github.io/six-state-boundary/crossbasis.html?lang=es) · [Technical note · PDF](docs/basis-checks.pdf) · [Methods](docs/crossbasis.md) · [Analysis plan](docs/basis-plan.md) · [Conditional intervals](experiments/cross-basis/settings.csv) · [Sensitivity table](experiments/cross-basis/decisions.csv)

In the Toronto data, three matched bases give a positive six-state margin. **All five readable mismatched pairs contradict a prediction of the same model.** A sixth pair has ambiguous labels. At Waterloo one of six conflicts, and that signal disappears when we reserve the statistical error budget across both tables.

```sh
python -m sixstate crosscheck examples/toronto.csv --frame phi+
python -m sixstate crosscheck examples/waterloo.csv --frame phi- --family 18
```

At Waterloo, select **YZ**. Its first cell is four fixed-margin steps outside the accepted range. Switch the error budget to **18** and inspect the same four cells. [How the count windows work](docs/crossbasis.md#how-far-is-a-flag-from-changing)

Use `decision` for the joint check. The [sensitivity analysis](docs/crossbasis.md#is-there-a-k-that-allows-a-conclusion) finds where a joint fit first becomes possible and when the margin loses its sign. Inspect `matched` to see what would have happened if you had discarded the controls. This retrospective analysis assumes aligned axes, a stationary Bell-diagonal state and factorizable response at `K=1`. It cannot assign a cause to a discrepancy or certify a key. [Input format and reproduction](docs/crossbasis.md#reproduction)

## What gets lost when a lab pools four outcomes into two?

[**Open the coincidence audit**](https://andrsbv.github.io/six-state-boundary/coincidences.html) · [Abrir en español](https://andrsbv.github.io/six-state-boundary/coincidences.html?lang=es) · [Input CSV](examples/lavoie-2010.csv) · [20 sensitivity comparisons](experiments/lavoie-sensitivity.csv)

Of 4,010 Z errors in the matched settings of [Lavoie et al., Table III](https://arxiv.org/pdf/1005.1258#page=9), **1,736** fall in one cell and **2,274** in the other. Pooling them gives a negative margin band at equal response. Keeping both counts reveals that the balanced Bell model with equal cell response fails a symmetry check.

Run the fixed-table analysis at a hypothetical 1.17-fold response bound.

```sh
python -m sixstate coincidences examples/lavoie-2010.csv --frame phi- --gamma 1.17
```

The browser accepts aggregate CSV tables and exports a [report you can verify in Python](docs/coincidences.md#recompute-a-comparison-in-another-implementation).

The balanced KL calculation gives a negative interval. An equal-tail binomial check gives an empty set at this bound. **No common response bound yields a strict sign with both constructions** for these matched counts under the balanced model. The [derivation and checks](docs/coincidences.md) explain why and show how to use your own counts. This retrospective example uses published photon coincidences under explicit sampling assumptions. The original experiment investigated entanglement unlocking. It did not run QKD.

## How much calibration error would change the answer?

[**Compare the nearest boundary channels**](https://andrsbv.github.io/six-state-boundary/?lang=en#sensitivity). For A, the smallest per-axis tolerance that reaches equality is **0.36068 percentage points**. Holding the average fixed raises it to **1.68858 points**. The tool returns an actual triple attaining each distance. [Proof and independent optimization checks](docs/sensitivity.md)

## Try to fool the first estimate

1. Open the [atlas](https://andrsbv.github.io/six-state-boundary/atlas.html?seed=8). Choose **A**, then **B**. Move the marker with the pointer or arrow keys. The mean and reference Bell overlap stay fixed.
2. Go back to **A**, keep seed **8**, and choose **Measure this channel**. The first 3,000 matched observations suggest a positive margin of **+0.02557**. The true margin is negative. The confidence band still contains zero.
3. Choose **Run to stop**. At 1,536,000 observations the band lies entirely below zero. Select **Inspect latest interval** and export the CSV.
4. Try **Boundary**. With this seed the evidence stays inconclusive through the final batch. Abstention is a valid outcome.

Seed 8 was chosen to illustrate a misleading first look. See the [binomial calculation](experiments/README.md#a-check-independent-of-monte-carlo) for the frequency of that error under A. The interactive experiment runs locally, from `docs/atlas.html` with its adjacent files. No account, server or quantum hardware is needed.

## Check the evidence yourself

From a checkout, use Python 3.10+ with no third-party dependencies for the core commands.

```sh
git clone https://github.com/andrsbv/six-state-boundary.git
cd six-state-boundary
python -m sixstate envelope 0.28
python -m sixstate sensitivity 0.23 0.28 0.33
python -m sixstate channel 0.23 0.28 0.33
python -m sixstate counts --totals 1000 1000 1000 --errors 253 283 269
python -m sixstate replay examples/seed-8.csv
```

The optional `python -m pip install .` installs the equivalent `six-state` command. Numeric rates are fractions in X, Y, Z order. Commands emit JSON.

| Input | Use it to answer |
|---|---|
| `envelope` | How much can the margin vary among physical channels with a known mean? |
| `channel` | Which margins and Bell weights follow from known model probabilities? |
| `sensitivity` | What is the nearest boundary point with and without a fixed mean? |
| `verify-crosscheck` | Does a saved report reproduce from the original counts and assumptions? |
| `crosscheck` | Do the mismatched measurements contradict the model used for the three matched bases? |
| `coincidences` | Are all four cells in each basis consistent with the model at a given gain bound? |
| `counts` | Does one checkpoint of calibration data support a strict sign? |
| `replay` | When did the evidence first support stopping? |

For a saved run, pass a CSV path or `-` for standard input. The six required columns are `nx,ny,nz,ex,ey,ez`, cumulative matched counts and errors by basis. All counts must be integers. Each stream starts with at least one observation, then may pause while others advance. The reader validates increments, limits inputs to 10,000 checkpoints and 10 million observations per basis, and ignores any verdicts stored in the file. [Example CSV](examples/seed-8.csv)

Use synthetic counts or appropriately authorized, aggregate calibration data. Never supply keys, raw bit strings or sensitive information.

## Can a different bound save measurements?

[The projected-margin experiment](docs/projection.md) compares three methods on identical sample paths. It uses an exact quadratic expansion and a fixed grid of eleven looks. On 32 off-boundary synthetic channels it saved **6.46%** of the mean cost relative to Clopper–Pearson boxes, with **6.49%** in the replication. It missed the 10% target. At one channel the candidate actually cost **36.44% more**.

[Plan committed before evaluation](https://github.com/andrsbv/six-state-boundary/blob/339933d19fc7fd333da548c2bf0afdeb2dd1af15/docs/protocol.md) · [All 36 channels](experiments/pilot-data/projection.csv) · [Derivation and replication](docs/projection.md#derivation)

For predeclared equal totals of 1,000 × 2^k per axis, k from 0 to 10, use `python -m sixstate replay examples/seed-8.csv --method projected`. Pick a method before collecting data. The default mixture allows arbitrary inspection times. Running several methods and choosing the earliest convenient answer has no joint 99% guarantee.

## What did adapting the measurements buy?

The first pilot found a **5.69%** saving on channel B with one heuristic. A follow-up put two schedulers on the same confidence grid and paired their synthetic streams across 31 new labelled channels. On that test set the aggregate effect was small. It missed the exploratory target of 10%.

| Paired experiment | First seed | Second seed |
|---|---:|---:|
| Replicates per policy | 63,488 | 63,488 |
| Mean cost saved by adapting | 0.526% | 0.480% |
| Unresolved, equal allocation | 12,266 | 12,262 |
| Unresolved, adaptive allocation | 12,270 | 12,263 |

A balanced channel cost more under the adaptive scheduler. Near the boundary, most runs in one family used the full budget. The [study notes](docs/matched.md) explain the weighting, Monte Carlo uncertainty, design differences and limits of the comparison. The [pilot](experiments/README.md) also gives a conditional information lower bound.

## What the sign means

For a stationary, trusted Pauli model with independent observations and all three matched-basis errors at most one half, the six-state margin is

$$
D(q)=\max_{i\in\{X,Y,Z\}}\left[(1-q_j-q_k)^2-q_i(1-q_i)\right],\qquad \{i,j,k\}=\{X,Y,Z\}.
$$

Under [Mishra and Senthilkumar, Corollary 1](https://arxiv.org/pdf/2612.06566#page=3), a positive margin permits a positive **asymptotic** secret-key rate with classical postprocessing. The cited theorem is a recent preprint. The [geometry note](docs/geometry.md) shows why at 28% mean error the largest component determines the sign, with a crossover near 29.6886%.

**This is a calibration study.** D is dimensionless. It gives no key length, secure throughput or finite-key certificate. The nominal 99% confidence guarantee concerns the sign on one trajectory under stated assumptions. The coincidence audit has its own fixed-table sampling assumptions and error budget. Drift, dependence, untrusted measurements and repeated selection of favorable trials are outside that interpretation.

## Reproduce and contribute

```sh
python -m unittest discover -s tests -v
python scripts/results.py --check
python scripts/figure.py --check
```

Node.js 18+ enables the JavaScript cross-checks. For the numerical studies, use a separate Python 3.12 environment.

```sh
python -m pip install -r experiments/requirements.txt
python -m unittest discover -s experiments -v
python experiments/basis_study.py
python experiments/xy_study.py
python scripts/review.py
python scripts/reproduce.py
```

The last command regenerates both seeds and checks all sixteen CSV files without overwriting the originals. The experiment tests also regenerate the optical comparison and four cross-basis tables. Run `python experiments/optical.py` to print it. [Contributing](CONTRIBUTING.md) covers browser tests and how to propose a competing allocation rule.

### Reading

- [Kaufmann, Quadeer and Elkouss](https://doi.org/10.1103/5f1m-p865) on estimating Bell-diagonal states with separable measurements.
- [Sun, Bhatti and Elkouss](https://arxiv.org/abs/2611.37185v2) on limits of classical postprocessing in six-state QKD.
- [Mishra and Senthilkumar](https://arxiv.org/abs/2612.06566) on the Pauli-channel criterion implemented here.
- [Kaufmann, Cappé and Garivier](https://jmlr.org/papers/volume17/kaufman16a/kaufman16a.pdf#page=7) on information lower bounds for adaptive sampling.

Independent research software. The studies and software have not been peer reviewed. [MIT license](LICENSE).
