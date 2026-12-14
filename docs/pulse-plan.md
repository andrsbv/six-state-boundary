# What if the control pulse itself drifts?

This exploratory design extends the [ideal-control result](https://github.com/andrsbv/six-state-boundary/blob/fa99bd0523d94681b95ba91ce61d98f431a34265/docs/axis-drift.md). That result and the algebra of a perturbed rotation informed the choices below. This record precedes the new numerical grid. It is a public design note, with no independent registration or review.

## Fix the decision problem

Keep the leading example from the earlier study. One of two sources at indices 3881 and 3962 emits 9,000,000 independent pairs, with equal priors on the source. The joint analyzer can drift by up to 3° on each pair. Compare identity with a nominal half turn on qubit two. Correct the ZZ sign when a pulse was requested.

Allow two simultaneous errors in that pulse. Its rotation is $\pi+\delta$ and its axis is $Y\cos\phi+X\sin\phi$. Bound $|\delta|$ by $D$ and $|\phi|$ by $\gamma$. All three error sequences can vary together and are fixed before the private control randomness and outcomes. The two sources may have different worst schedules. Average the two worst conditional accuracies. Keep ideal reporting, no losses, classical memory and no auxiliary calibration pairs.

## Report the comparison

- For a constructive bound, compare private fair control and a biased probability chosen to balance the residual background at zero and maximum rotation error. Use the same per-pair score $x(1-0.46z)$ in both arms. Include ties and count every pair.
- For an upper bound, seek mixtures of admissible schedules under which both control choices give the same corrected law within each hypothesis. Allow any history-dependent choice and decoding of the complete record.
- Require a constructive lower bound strictly above the [ideal adaptive separable ceiling](event-bound.md) for a win. For a loss require an upper bound on the whole control family strictly below the attained ideal XY accuracy. Show unresolved cases and distinguish a change in a guarantee from a change in actual success.
- Tabulate $D$ at 0, 1, 2, 2.5, 3, 3.5, 4 and 5 degrees. Use phase bounds of 0 through 2,000 microdegrees in steps of 250, then 2,500 and 3,000. Examine rotation alone at 3°, phase alone and their combination. Refine sufficient witnesses on the integer millidegree and microdegree grids. These are model parameters, with no hardware calibration data.
- Reconstruct probabilities independently from complex matrices, check the control mixture and verify directed numerical bounds against separate calculations. Publish the decoder, assumptions, results and repeatable checks whether or not an advantage survives.
