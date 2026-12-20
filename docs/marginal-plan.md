# Does one analyzer keep the same marginal across two settings of its partner?

This is an exploratory reanalysis of previously inspected aggregate coincidences. The [earlier analysis](crossbasis.md) already examined the association **within** each setting. Here we compare distributions **between** settings. This commit fixes the contrasts and reporting rule before computing those new contrasts. Neither dataset is held out or independently registered.

## Inputs

Use the unchanged [Waterloo](../examples/waterloo.csv) and [Toronto](../examples/toronto.csv) transcriptions at revision 8e72a3f8, including the axis ordering and exclusions in [the source record](basis-plan.md). Leave the ambiguous Toronto YZ block out. Do not combine experiments. Keep the matched settings out of all six comparisons.

## Question and reporting rule

For each station in turn, hold its basis fixed at X, Y or Z. Vary the partner over the other two bases in X, Y, Z order. Collapse over the partner's result to get two pairs of counts, local outcome 0 and local outcome 1. Compare the odds of 0 in the first setting to those in the second. For example, the first station at X uses row totals from XY and XZ. The second station at X uses column totals from YX and ZX.

Assume the two observed proportions within a comparison arise from independent binomial counts given their totals. Invert inclusive conditional tails under [Fisher's noncentral hypergeometric law](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.nchypergeom_fisher.html). Allocate 0.01 / 24 to each tail for twelve planned comparisons across the two datasets, including missing ones. Reusing observations between comparisons is allowed by the union bound. This budget is separate from the earlier analyses.

Report every contrast, the signed difference in percentage points, the two-sided interval for the odds ratio and whether it excludes one. Mark missing inputs and uninformative margins separately. Never count either as agreement. Do not retune this rule by dataset. Check against a second numerical implementation, exhaustive small examples and exchange of station labels. Include synthetic cases that distinguish marginal stability from within-setting independence.

The null concerns recorded outcomes conditional on coincidence. Data selection, temporal drift, detector response and sampling dependence can all affect this comparison. No claim about physical signaling, a specific fault, secret keys or the original authors' conclusions follows. For experimental context see [Smania et al., Quantum 9, 1760 (2025)](https://doi.org/10.22331/q-2025-06-04-1760).
