# Calibration study design

This is an exploratory follow-up to the [fixed decoder](https://github.com/andrsbv/six-state-boundary/blob/3c618067888da03269395884f3f43d74b6314303/docs/robust-parity.md). Earlier results and rough signal sizes motivated this design. This record fixes the model and comparisons before computing the new numerical bounds.

## Question

Does the advantage of a within-pair joint measurement survive when one analyzer points in the wrong direction? Use the same two-qubit family, known A and B, equal priors, and one source for the run. Use the same 18 combinations of 1, 4 or 9 million independent pairs and index gaps 1, 41, 81, 121, 161 or 241 about 3921.5. Report nine million pairs and gap 81 first, and gap 1 as a small-signal check.

## Physical assumptions

Measure ZZ jointly with $X\otimes(Y\cos\theta_i+X\sin\theta_i)$. The angles may vary arbitrarily within a known absolute tolerance. They are fixed before the private control choices and outcomes. The worst schedule is allowed to differ between the two hypotheses. Average the two worst conditional success probabilities with equal weights. This is a more demanding target than a single shared, constant misalignment.

Compare a fixed apparatus with one allowing a trusted local Pauli Y on the second qubit before measurement, followed by a sign correction on the reported ZZ outcome. Charge each pair once, allow classical memory, and retain the full record for any converse. The intended protocol uses independent fair choices on every pair. No other axes, external reference measurements, label flips, losses or key claims enter this study. The trusted pulse is an extra physical resource.

## Criteria

- Seek a finite-sample minimax characterization using the two extreme attenuations. Test the operator signs, the reduction for random controls and a failure mechanism for predictable controls.
- Use a constructive lower bound and a separate upper bound on any decision using the allowed controls. Call an advantage only if the lower bound exceeds the earlier **ideal adaptive separable ceiling**. Call a loss only if an upper bound falls below the **attained ideal all-XY baseline**. Keep an unresolved band between them.
- Report reproducible witnesses on a millidegree grid from 0° to 25°, including the angle at which the worst case becomes indistinguishable. Treat a witness as a sufficient tolerance, not an exact physical transition. Show the result at 3° and the effect of a much smaller fixed-axis error.
- Cross-check the numerical enclosures with independent complex matrix calculations, direct sums on small experiments and floating-point tail calculations. Record inconclusive comparisons. Provide code that reruns the comparison at a user-specified tolerance.
