# Which counts drive the off-axis discrepancy?

[Explore the measurements](https://andrsbv.github.io/six-state-boundary/residuals.html) · [Probar en español](https://andrsbv.github.io/six-state-boundary/residuals.html?lang=es) · [Analysis plan](https://github.com/andrsbv/six-state-boundary/blob/169cabb0e6b3a5690f629390d5659e6822fbfb54/docs/residual-plan.md) · [Exact totals](../experiments/residuals/summary.csv) · [Exact rows](../experiments/residuals/settings.csv)

The first station contributes most in Waterloo, parity in Illinois, and the second station in the Toronto transcription. These three observations survive a change of reference exposure. **One is sensitive to a single axis pair.** [Remove ZY from Toronto](https://andrsbv.github.io/six-state-boundary/residuals.html?source=toronto&omit=ZY) and parity overtakes the second station.

## Count tables and scope

This is a descriptive analysis of three existing tables. It uses the off-axis pairs XY, XZ, YX, YZ, ZX and ZY. The [analysis plan](residual-plan.md) specified the score and the two references before the decomposition. The tables had already been studied. The Illinois correction and the exploratory deletion checks came later.

- [Waterloo](../examples/waterloo.csv) uses the B and D outcomes in [Lavoie et al., Table III, p. 9](https://arxiv.org/pdf/1005.1258#page=9).
- [Illinois](../experiments/detectors/illinois-adjusted.csv) uses [Altepeter, James and Kwiat, Fig. 7b, p. 30](https://research.physics.illinois.edu/QI/Photonics/tomography-files/tomo_chapter_2004.pdf#page=30). DV is 19,706 after [correcting the transcription](https://github.com/andrsbv/six-state-boundary/pull/3). The authors already adjusted the counts for accidentals and detector efficiencies.
- [Toronto](../examples/toronto.csv) reuses the [recorded transcription of Adamson, Table 2.1](basis-plan.md). The original thesis table could not be independently rechecked for this analysis. YZ repeats a label in the transcription, so both references use the same five readable pairs. YZ remains blank, including when ZY is omitted.

The three acquisitions have different totals and corrections. Compare shares within a source. A score alone gives no significance level, ranking of instruments, diagnosis of a detector, or evidence of entanglement.

## Four contributions

A Bell-diagonal reference can be written as $\rho=(I\otimes I+\sum_{j=X,Y,Z} t_j\sigma_j\otimes\sigma_j)/4$. The local means vanish. Measuring different Pauli axes removes the diagonal correlation as well, so each of the four joint outcomes has probability $1/4$ for every Bell mixture. This idealized reference supplies a comparison even when the data depart from its assumptions.

Let $a,b,c,d$ be the counts in order 00, 01, 10, 11. Let $N=a+b+c+d$ and $A=a+b-c-d,\ B=a-b+c-d,\ C=a-b-c+d$. For a positive reference total $\mu$, the score is half the Pearson discrepancy.

$$
Q = \sum_{x\in(a,b,c,d)}\frac{(x-\mu/4)^2}{2(\mu/4)} = \frac{(N-\mu)^2+A^2+B^2+C^2}{2\mu}.
$$

The identity follows by projecting the four cell residuals on the four orthogonal sign vectors for total, first station, second station and agreement. Each vector has squared length four. The program accumulates each squared term across settings before finding the largest sum. Ties are retained and a zero score has no shares.

**A product table is an important check.** Take $(9,3,3,1)$. Its two stations are independent, yet $C=4$ and the parity term is $1/2$ for $\mu=16$. The centered numerator $NC-AB=4(ad-bc)$ is zero. The CSV reports this numerator separately. It is not a fifth term in the score.

## Six primary comparisons

A shared reference uses the arithmetic mean of the included off-axis totals within that source. A local reference uses each row’s own total and therefore forces its total-count term to zero. It also changes the weights of the other three terms. Neither choice estimates a calibration. Values below are rounded after summing exact fractions.

| Source | Reference | Total term | Station A | Station B | Parity | Score | Total share | Largest share |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Waterloo | Shared | 13.97 | 58.93 | 9.16 | 10.37 | 92.43 | 15.11% | A 63.76% |
| Waterloo | Local | 0 | 58.35 | 9.14 | 10.26 | 77.75 | 0.00% | A 75.05% |
| Illinois | Shared | 5.66 | 91.84 | 99.83 | 546.96 | 744.30 | 0.76% | Parity 73.49% |
| Illinois | Local | 0 | 91.91 | 100.00 | 545.34 | 737.24 | 0.00% | Parity 73.97% |
| Toronto | Shared | 811.16 | 1,007.96 | 4,428.03 | 3,853.81 | 10,100.96 | 8.03% | B 43.84% |
| Toronto | Local | 0 | 999.68 | 4,442.25 | 3,927.14 | 9,369.07 | 0.00% | B 47.41% |

## Exploratory sensitivity

Remove each of 17 observed pairs in turn and recompute both references. Of 34 comparisons, 32 retain the same largest term. The two changes both come from Toronto ZY. With the shared mean, the remaining parity share is 41.67% and B accounts for 40.05%. With local totals those shares are 46.44% and 43.99%. This deletion exercise describes influence. It supplies no reason to discard the observation.

## Reproduce

From the repository root, the first four commands use the Python standard library. The CSV reader expects XX, YY and ZZ for compatibility with the other instruments. They are never scored or used in the mean. JSON represents exact fractions as strings. The browser works offline with the 17 included rows and exports decimal CSV.

~~~sh
python -m sixstate.residuals examples/toronto.csv --omit ZY
python -m sixstate.residuals experiments/detectors/illinois-adjusted.csv --reference local
python experiments/residuals/study.py --check
python -m unittest discover -s tests -p test_residuals.py
python -m pip install -r experiments/requirements.txt
python experiments/residuals/optics.py
~~~

The [core tests](../tests/test_residuals.py) enumerate all 624 nonempty four-cell tables with entries from 0 through 4 and compare the direct formula with the decomposition under both references. They also check uniform counts, independent outcomes, pure parity imbalance, station exchange and missing rows. The [browser tests](../scripts/browser.py) compare the exported scores and each contribution against exact Python results in all 40 cases.

### Independent optical calculation and KwiatLab comparison

[Explicit complex projectors](../experiments/residuals/optics.py) check the 17 observed pairs under both references and each of four Bell states, giving 136 comparisons. A [matched-axis control](../experiments/test_residual_study.py) uses the opposite YY and XX parity of the same Bell state to catch a spurious uniform implementation. The external comparison calls the public quadratic scoring helper directly with zero background and unit weights. No MLE optimization is involved.

The pinned [KwiatLab source](https://github.com/KwiatLab/Quantum-Tomography/commit/225dee004af8e2082e8a72b2f60eb53b1d78cd37) still calls the removed NumPy alias in this helper. The calculation below adds the two files from [PR 90](https://github.com/KwiatLab/Quantum-Tomography/pull/90) at [e12ecf6](https://github.com/andrsbv/Quantum-Tomography/commit/e12ecf695e92fa7df9e3141556731e18a9dda0d1) to an isolated checkout. The three new regression cases separately cover fractional predictions and zero predictions. All 136 optical cases have positive predictions.

~~~sh
work=$(mktemp -d)
python3.12 -m venv "$work/env"
py="$work/env/bin/python"
"$py" -m pip install numpy==2.4.6 scipy==1.17.1 matplotlib==3.11.0 tomli-w==1.2.0 pytest==9.2.0
git clone https://github.com/KwiatLab/Quantum-Tomography.git "$work/lab"
git -C "$work/lab" checkout --detach 225dee004af8e2082e8a72b2f60eb53b1d78cd37
git -C "$work/lab" fetch origin refs/pull/90/head
git -C "$work/lab" restore --source=e12ecf695e92fa7df9e3141556731e18a9dda0d1 -- src/QuantumTomography/TomoFunctions.py Tests/test_log_likelyhood.py
export PYTHONPATH="$work/lab/src"
"$py" experiments/residuals/optics.py --kwiat
(cd "$work/lab" && "$py" -m pytest -q Tests)
~~~

In the Python 3.12.16 run the maximum absolute errors were 1.67 × 10⁻¹⁶ for probabilities and 6.83 × 10⁻¹² or less for the scores. Absolute tolerances were 10⁻¹⁵ and 10⁻⁹, respectively, with zero relative tolerance. All 71 upstream tests including the three new cases passed in this combined checkout. The run emitted 16 warnings, including solver evaluation limits in randomized three-qubit tests. The independent detector tuple patch was absent from this checkout.
