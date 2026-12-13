# Design record · Does a second parity pay for itself?

This is a theoretical follow-up to the [nine-setting example](https://github.com/andrsbv/six-state-boundary/blob/10ddb9678ac24c7e5a0c4945922ab64c2521a8dc/docs/resolution.md). We know the original contrasts and have used rough calculations to pick a range where a difference looks plausible. This record fixes the measurement, budget and comparison grid before computing the new numerical enclosures. It is exploratory.

## Resources and target

Use two equally likely, fully specified IID sources from the [XY family](hidden-xy.md). One copy is one two-qubit pair. Count every pair, including discarded observations. Compare the probability of correct identification after a fixed number of pairs. No calibration is fitted. The source index is fixed for the entire run.

- Primary comparison. Use 9,000,000 pairs and the original indices 3921 versus 3922. The baseline measures XY on every pair. Also seek an upper bound for **every adaptive sequence of finite-outcome separable measurements on individual pairs** with only classical memory between pairs. Do not extend it to quantum storage or joint operations across pairs.
- Larger contrast. Keep the midpoint at 3921.5 and move the two alternatives 81 steps apart (3881 versus 3962). This example tests whether a small effect in the primary comparison can become easier to interpret.
- Sensitivity. Cross gaps 1, 41, 81, 121, 161 and 241 with budgets 1, 4 and 9 million and independent flips of the reported ZZ sign with probability 0, 0.10, 0.25 and 0.50. Keep XY untouched. Use the ideal separable comparator in every row. These flips model one readout imperfection only.

## Fixed measurement and decision

Measure the commuting observables ZZ and XY together on each pair. The joint projections may be entangled within each pair. Record $z,x\in\{-1,+1\}$, with z the possibly flipped ZZ label. Let $t=0.46(1-2r)$ for flip probability r. Conditional on z, the probability of $x=+1$ under index h should be $(1+(h/250000)/(1+zt))/2$. Check this directly against density matrices.

For each label keep the first $\lfloor N(1+zt)/2\rfloor-\lceil10\sqrt N/3\rceil$ results. If either group is short, use a fair guess. Otherwise count the positive XY results in the two retained groups. Weight those counts by $1-t$ and $1+t$, respectively, and select the larger index at or above the midpoint of the two expected weighted counts. Fix this rule regardless of whether a likelihood test would do better.

## Evidence and failure conditions

Use integer intervals for the binomial masses and the probability of meeting both quotas. Include the fallback guesses. Try to prove a finite-budget ceiling for the adaptive separable class by bounding the variance of each conditional likelihood score and smoothing the absolute total score. Count a separation only where the attainable lower endpoint exceeds the comparator's upper endpoint. Preserve every inconclusive row.

Verify the projectors, small counts by exhaustive enumeration, selected large rows by separate numerical summation, and the limit of a fully random label. Publish the derivation and code. This experiment does not measure hardware performance, produce secret keys or test the distillation theorem.
