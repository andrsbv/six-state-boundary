# Sampling plan · What does one XY step resolve?

This is a follow-up to the [fixed-table example at 07f7169](https://github.com/andrsbv/six-state-boundary/blob/07f71697ff3d88cc62eeff153bc12c8f9f87929b/docs/hidden-xy.md). The transition and the illustrative K are already known. This file fixes the new calculations before computing or simulating their results. The choices are retrospective. There is no independent registration, new instrument data or external review.

## Question and data generation

When two **expected** tables lead to different decisions, how well can an observer identify the generating state from a fresh run? How often would the **XY control alone** flag each state?

Use the same physical family with $e=h/250000$. At each of nine settings collect $n$ independent outcomes at equal response, independently across settings. The XY probabilities in 00, 01, 10, 11 order are $(1+e,1-e,1-e,1+e)/4$. Only XY depends on $h$. Fix the sample size in advance. No stopping, drift, loss model, joint measurements on multiple copies or fitted calibration.

Primary pair A and B has $h=3921,3922$ respectively. Primary exposure is $n=1000000$ per setting, with $K=1.05095$ and nine comparison slots. Keep these choices even if the two states prove practically indistinguishable.

## Endpoints

1. **Best single-run classification.** Give each state prior probability 1/2 and use 0–1 loss. Compute the likelihood-ratio cutoff on XY agreements, choosing B on ties. Report both directional error rates and average accuracy from binomial tails. Count the other eight settings in the exposure. They have the same distribution under both hypotheses. An accuracy at or below 55% is our illustrative near-chance region, not a test of significance. Also give a necessary sample size for 95% accuracy via the total variation upper bound from the product affinity. Do not interpret this lower bound as a sufficient design.
2. **Flag probability conditional on balanced margins.** Condition on the two XY zero-outcome totals both being $n/2$. Use the published inclusive two-tail rule with risk $0.01/(2m)$ per tail for $m$ slots. Sum the normalized conditional masses at odds $((1+e)/(1-e))^2$ outside the count window. Report the interval of accepted counts and both tails. Include the null at odds 1 and the boundary at odds K. These are probabilities for a single control, never the probability of the joint sign.
3. **Flag probability with random margins.** For the primary pair and settings only, draw 4096 independent multinomial tables per state with NumPy PCG64 seeded separately by `SeedSequence([20261213, h])`. Test both tails at the observed margins. Report the flag count, rate and binomial Monte Carlo standard error for each run. Keep all draws. This estimates the unconditional rate, with no assumption that it equals endpoint 2. Do not use the simulated difference to rank the states.

## Sensitivity and checks

- Evaluate endpoints 1 and 2 for 10000, 100000, 1000000 and 4000000 events per setting. Include the wider pair 0 vs 5000 in endpoint 1. Cross $h=0,815,816,3921,3922,5000$ with $K=1,1.05095$ and $m=9,18$ in endpoint 2. The index h always specifies a state, even when the expected counts are fractional.
- Check the likelihood rule by direct summation at primary exposure and exact enumeration on small inputs. Check the conditional window by full-support normalization independent of the production tail search. Test both orientations and endpoints. Compare the random-margin shortcut against complete reports on a subset.
- Report discrepancies and changes to this plan alongside the results. Release the code, pinned numerical environment, tables and checks. Interpret findings only for the stipulated measurement and sampling model. Do not infer a finite-key guarantee or identify a physical cause.

The separation of aims, generating model, estimands, methods and performance measures follows [Morris, White and Crowther (2019)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6492164/).
