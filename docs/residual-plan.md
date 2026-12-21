# Analysis plan · Where does the off-axis discrepancy come from?

The existing detector replay compares file formats. This experiment keeps the four outcome labels fixed and examines a score for a physical reference. The source tables have already been studied in this repository. Record the following choices before computing this decomposition. All comparisons are descriptive.

## Data

Use XY, XZ, YX, YZ, ZX, ZY in that order. Read [Waterloo](../examples/waterloo.csv), [Illinois with published adjustments](../experiments/detectors/illinois-adjusted.csv) and [Toronto](../examples/toronto.csv). Omit the unreadable Toronto YZ setting and label it missing throughout. Do not combine the sources or use matched settings to estimate exposure. See [detector sources](detectors.md) and [Toronto transcription](basis-plan.md).

## Reference and outcomes

For an ideal Bell-diagonal reference measured on different Pauli axes, each outcome has probability 1/4. Take an expected setting total equal to the arithmetic mean of the available off-axis totals within a source. Repeat with each setting's own observed total. These are two reference choices. Neither estimates hardware calibration.

Use half the Pearson discrepancy, the quadratic score in Quantum-Tomography's public `log_likelyhood` helper, with no background or drift. For each source and each reference, report the exact additive contributions from total count, the two one-station contrasts, and parity. Select the largest **sum across settings** by exact value, preserving ties, and report the fraction due to total count. Report both the full and per-setting scores even if the ordering changes.

A parity imbalance can come from the margins alone. Also report the centered parity numerator and check an exactly independent product table. Use a uniform table with varying totals and a balanced parity-only table as controls. Verify the sum against the four-cell formula using rational arithmetic and independently check predicted probabilities with complex projectors. Cross-check the external helper separately from the reference implementation. Include the tested source revision, any patch and tolerances.

No significance tests, selection of a best state, error bars, detector attribution or key estimates. An adjusted table does not have a raw photon sampling law. A missing setting has no score.
