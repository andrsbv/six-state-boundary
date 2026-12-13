# Working on Six-State Boundary

A useful issue can be as small as one physical channel, the command that produced an unexpected result, and the assumption you think it violates. Use synthetic examples. Keep credentials, raw measurements, keys and personal data out of issues and test fixtures.

To check a research result, start with [the review guide](REVIEW.md). Include the revision and a minimal, reproducible example or derivation. The [scientific check form](https://github.com/andrsbv/six-state-boundary/issues/new?template=scientific-check.yml) accepts replications and counterexamples.

## Before opening a pull request

- Run `python -m unittest discover -s tests -v` from the project root. Install Node.js 18 or later to run the browser math comparisons rather than skipping them.
- Run `python scripts/results.py --check` and `python scripts/figure.py --check`. To intentionally rebuild a derived file, omit `--check` and review the change.
- For numerical changes, follow the reproduction commands in [the README](README.md#reproduce-and-contribute). Keep reference outputs and newly generated runs separate until the change is explained.
- For interface changes, run `python scripts/assets.py` after editing JS or CSS so the published HTML requests the matching files. Use Chrome or Chromium and `python -m pip install playwright==1.55.0`. Run `python scripts/browser.py`. The browser checks local files, English and Spanish text, CSV download and Python replay. Keep the site usable offline and by keyboard.
- Keep the original source, theorem number, model and numerical tolerance visible when adding a criterion. Distinguish a preprint from a reviewed publication.

## A useful next experiment

Can an alternative scheduler improve on the matched comparison without increasing abstention? Start with `choose` in [matched.py](experiments/matched.py). A selector sees only past cumulative successes and sample sizes, each an array of shape (active trials, 3). Return an integer array of the same shape whose rows appear in `OPTIONS`. Evaluate with `compare(q, trials, rng, selector=your_rule)`.

Keep both policies on the same prefix grid. Separate tuning channels from a new evaluation set and publish the choice before running the comparison. Report restricted mean cost, abstentions, incorrect signs, seed, cap, number of trials and paired Monte Carlo uncertainty. Include cases where the rule loses. If you introduce more possible counts, revisit the confidence budget.

## Reproducing the XY transition

At 3,921 steps and K = 1.05095, the decision is positive. One more step moves two counts and leaves the matched margin unchanged. A regression test should check both sides, including the size of the gap or overlap between the first joint fit and the loss of the matched sign.

- Run `python experiments/xy_study.py` to check the two synthetic tables and the twelve reference rows.
- Run `python -m unittest discover -s experiments -p 'test_xy_study.py'` for the independent density-matrix and conditional checks.
- Run `python -m unittest discover -s tests -p 'test_browser_crosscheck.py'` to replay all 66 JavaScript reports through the Python verifier.

## Data layout

- `examples/lavoie-2010.csv` holds published, aggregate coincidences with [provenance and selection rules](docs/coincidences.md). The optical tests regenerate `experiments/lavoie-sensitivity.csv`. Use synthetic fixtures for new issues.
- `examples/seed-8.csv` is a cumulative browser trace. The seed drives a demonstration PRNG, never key material.
- `experiments/pilot-data` and `experiments/validation-data` contain the reference Monte Carlo runs. These use NumPy PCG64, independently of the browser example.
- The browser's export matches the core CLI schema. The richer pilot tables have their own [data dictionary](experiments/README.md#reproduce-both-runs).

Small, focused changes with a failing example or a numerical comparison are especially helpful.
