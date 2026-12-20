# One analyzer, two partner settings

[Explore Waterloo](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=waterloo#marginals) · [Explore Toronto](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=toronto#marginals) · [Locked plan](https://github.com/andrsbv/six-state-boundary/blob/479bd350f4a4d805f0fbaf3dc2816fbd58dc664a/docs/marginal-plan.md) · [All twelve rows](../experiments/cross-basis/marginals.csv)

**Waterloo has six informative contrasts and none excludes equal odds. Toronto has four informative contrasts and all four exclude equal odds. Two Toronto contrasts remain missing.** The largest absolute difference in these tables is 3.186 percentage points at the second Toronto analyzer with X fixed. These statements concern recorded coincidences and the specified sampling model.

## What changed in the question?

The [existing controls](crossbasis.md) ask if outcomes within a setting are associated. A margin sums over one of those outcomes. An association can change while both margins stay fixed. A marginal can also change when neither table has an association.

For example, take two settings with 100 observations per cell. Replace the first table with rows (180, 180) and (20, 20). The cross-product ratio is still one in both settings. The first station's share of zeros changes from 50% to 90%. Instead use (180, 20) and (20, 180). Both shares are 50% and the cross-product ratio is 81. These examples are executable tests.

## Observations

Hold a local axis fixed. In each of the two mismatched settings, sum over the partner's outcome to obtain the counts of local zeros and ones. Subtract the second zero share from the first. Ratios below compare the odds of a zero in the first setting to the odds in the second. Intervals here are rounded for reading. Classification uses the full estimates.

| Source | Local side and axis | Settings | Difference (pp) | Simultaneous interval for the odds ratio |
|---|---|---|---:|---:|
| Waterloo | First X | XY / XZ | −0.837 | [0.88951, 1.05141] |
| Waterloo | First Y | YX / YZ | +0.170 | [0.92649, 1.09414] |
| Waterloo | First Z | ZX / ZY | +0.307 | [0.93206, 1.09965] |
| Waterloo | Second X | YX / ZX | −0.289 | [0.90951, 1.07435] |
| Waterloo | Second Y | XY / ZY | −0.146 | [0.91511, 1.08009] |
| Waterloo | Second Z | XZ / YZ | −0.062 | [0.91796, 1.08400] |
| Toronto | First X | XY / XZ | −1.288 | [0.92700, 0.97313] |
| Toronto | First Y | YX / YZ | — | YZ unavailable |
| Toronto | First Z | ZX / ZY | +1.236 | [1.02600, 1.07647] |
| Toronto | Second X | YX / ZX | +3.186 | [1.11058, 1.16510] |
| Toronto | Second Y | XY / ZY | −0.723 | [0.94833, 0.99457] |
| Toronto | Second Z | XZ / YZ | — | YZ unavailable |

For the second Toronto analyzer at X, the YX column totals are 74,524 and 85,875. The ZX column totals are 67,124 and 87,984. The two shares are 46.462% and 43.276%. This example was selected for illustration after calculating all twelve planned contrasts.

## Sampling and uncertainty

For each comparison, assume independent binomial samples given the two setting totals. Write their two rows as $(a,b)$ and $(c,d)$, with $n_1=a+b$, $n_2=c+d$ and $s=a+c$. Conditional on the total number of zeros $s$, the probability mass at $x$ is proportional to

$$
{n_1 \choose x}{n_2 \choose s-x}\theta^x,
\quad \max(0,s-n_2)\le x\le\min(n_1,s).
$$

Here $\theta$ is the ratio of the two zero odds. This is [Fisher's noncentral hypergeometric distribution](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.nchypergeom_fisher.html). Invert the inclusive upper and lower tails at $0.01/24$ each. At the true odds, the probability of exclusion in either tail is at most its allocated budget. A union bound across the twelve contrasts gives at least 99% simultaneous coverage **under those assumptions**, even when comparisons reuse observations. A missing pair still consumes its allocation. For a single user-supplied table the same conservative allocation applies. It does not extend across repeated file selection or earlier checks.

The [code](../sixstate/marginals.py) reuses the [mode-centered recurrence](../sixstate/crossbasis.py) and inverts tails numerically with a small outward guard. The conditional distribution is discrete. The floating-point calculations are not certified interval arithmetic. Missing data produce no interval. If only one local outcome occurs across both settings, the conditional support is a singleton and the reported interval is uninformative. JSON uses null as the upper endpoint for infinity. An interval containing one cannot demonstrate equality.

## Sources and limits

The [Waterloo counts](../examples/waterloo.csv) follow [Lavoie et al., Table III, page 9](https://arxiv.org/pdf/1005.1258#page=9). The [Toronto counts](../examples/toronto.csv) use the earlier [transcription and label decisions](basis-plan.md) for [Adamson, Table 2.1](https://hdl.handle.net/1807/24293). The Toronto PDF could not be independently rechecked for this extension. Its YZ setting remains excluded. Counts are aggregate coincidences from two different preparations. Neither dataset supplies event order or complete calibration records. Treat all results as exploratory, including the 99% model calculation.

Apparent differences may reflect selection, changing conditions, detection response or sampling dependence. No evidence here identifies the mechanism or establishes physical signaling. For context see [Smania et al., Quantum 9, 1760 (2025)](https://doi.org/10.22331/q-2025-06-04-1760). These comparisons make no statement about keys and leave the existing matched and cross-basis decisions unchanged.

## Reproduce

From the repository root, the first four commands run without scientific packages. Install the pinned research dependencies for the independent full-support check. Use Node.js for browser parity.

```sh
python -m sixstate marginals examples/waterloo.csv
python -m sixstate marginals examples/toronto.csv
python experiments/marginal_study.py --check
python -m unittest discover -s tests -p 'test_marginals.py'
python -m pip install -r experiments/requirements.txt
python -m unittest discover -s experiments -p 'test_marginal_study.py'
```

[Independent checks](../experiments/test_marginal_study.py) evaluate every support point with log factorials and check all 20 finite endpoints. [Core tests](../tests/test_marginals.py) also enumerate small tables and exchange stations. A separate [sample odds ratio regression](../experiments/upstream/README.md) uses synthetic counts in the billions. It is unrelated to these conditional intervals.
