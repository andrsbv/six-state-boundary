# A large-count regression in SciPy’s sample odds ratio

[Proposed patch](scipy-sample-odds.patch) · [Upstream implementation at the tested revision](https://github.com/scipy/scipy/blob/76d9fe3e8ef2422828c66125768545f236876bd9/scipy/stats/_odds_ratio.py) · [SciPy license](SCIPY-LICENSE.txt)

This folder holds a candidate fix for human review. It has not been submitted to or accepted by SciPy. The [marginal analysis](../../docs/marginals.md) uses a separate conditional calculation. The large synthetic table here exceeds that analysis's input limit.

## Small reproducer

Scaling every cell by the same positive integer must preserve the sample odds ratio. For this table the result is exactly 4. Exchanging the columns must give 0.25.

```python
import numpy as np
from scipy.stats.contingency import odds_ratio

n = 2_000_000_000
table = np.array([[2*n, n], [n, 2*n]], dtype=np.int64)
for cells in (table, table[:, ::-1]):
    print(odds_ratio(cells, kind="sample").statistic)
```

The first call on SciPy 1.17.0 and on the pinned Python source above returned approximately −0.6116860184 with an overflow warning. Each cell fits in a signed 64-bit integer. The diagonal product is 16,000,000,000,000,000,000, larger than 9,223,372,036,854,775,807. Multiplication wraps before division. A negative sample odds ratio is impossible for these counts.

The patch converts these four NumPy integer scalars to Python integers before forming either product. It retains a floating-point result, leaves zero-cell handling unchanged and adds two regression cases with overflow set to raise. It does not extend the public input range or change the conditional solver.

## Check before contributing

The patch is relative to SciPy revision `76d9fe3e8ef2422828c66125768545f236876bd9`. In a disposable checkout at that revision, set `PATCH` to the absolute path to the patch file.

```sh
git apply --check "$PATCH"
git apply "$PATCH"
git diff --check
```

Use the [SciPy development guide](https://scipy.github.io/devdocs/dev/) to build the edited checkout. From outside the source directory, verify the test target comes from the edited build and run its odds-ratio tests.

```sh
python -c "import scipy.stats._odds_ratio as m; print(m.__file__)"
python -m pytest --pyargs scipy.stats.tests.test_odds_ratio
```

Local verification used the pinned implementation and test file with installed SciPy 1.17.0 dependencies, NumPy 2.3.5 and Python 3.12. Both new cases failed before the fix. All 107 cases in that test module passed after the fix, including 105 existing cases. The isolated pytest runner issued an unregistered slow-marker warning. This was a module-level run without a complete SciPy rebuild or its full suite.

OpenAI Codex generated the proposed fix, tests and these notes. The patch is provided under the [SciPy BSD 3-Clause terms](SCIPY-LICENSE.txt). A person must review, understand and submit any proposed change, disclose the assistance and communicate directly with maintainers under [SciPy's policy](https://scipy.github.io/devdocs/dev/conduct/ai_policy.html).
