# How much does adapting the basis buy?

**On this grid, very little on average.** A sensitivity-based schedule reduced mean capped observations by 0.526% in the first run and 0.480% in the second. The 10% improvement targeted in the exploratory plan did not materialize. This is a result for one heuristic on a specified synthetic test set. It does not rule out better schedules.

## Why repeat the experiment?

The [pilot](../experiments/README.md) suggested a 5.69% saving for one channel under a time-uniform rule. A preplanned design had larger savings, but also changed the intervals. Here both arms have the same permitted review times, confidence construction, sample budget and underlying synthetic observations. This study changes the channels and the allowed allocations. It cannot attribute the difference from the pilot to any single factor.

## Paired protocol

1. Generate three independent Bernoulli streams at each of seven new triples and every distinct permutation. There are 31 labelled triples. Run 2,048 paired replicates per triple and seed. A triple with six permutations contributes six times the weight of a symmetric triple to the aggregate.
2. Start at 1,000 matched pairs per basis. Double the total at each of ten subsequent looks up to 3,072,000. At total N allow cumulative targets of N × (4,4,4)/12 or any permutation of N × (3,4,5)/12. Even the smallest new target exceeds the previous maximum.
3. The control always chooses equal targets. The adaptive arm uses only previous counts. It minimizes a first-order width proxy over those seven choices. For the current leading margin, each term is the absolute partial derivative times the estimated Bernoulli standard deviation divided by the square root of the proposed axis count. Estimates use half-count smoothing, with clipping to the model cube. Ties have deterministic axis order.
4. Simulate nested counts once at the allowed levels for each basis. Reveal only the prefix selected by each arm. The scheduler is called before drawing the next grid. A null selector that always picks equal counts must reproduce the control path exactly.
5. There are 31 predeclared counts per axis, one initial and three for each later look. At each count use an exact two-sided binomial interval with tail probability 0.01 / (2 × 3 × 31). The union bound covers every allowed prefix. Since the two policies share these prefixes, it also covers both within a paired replicate under the model. Extra counts require a new analysis. The equal arm receives the same wider correction, even though it could use a smaller grid alone.

## Results

A positive saving means the adaptive arm used fewer observations. Both simulations used 63,488 paired replicates. Totals below count pairs of simulated trajectories, not entangled pairs.

| Aggregate | Seed 794351 | Seed 446207 |
|---|---:|---:|
| Equal mean cost | 726,600.40 | 726,432.60 |
| Adaptive mean cost | 722,776.68 | 722,949.20 |
| Saving | 0.526% | 0.480% |
| Approximate 95% Monte Carlo interval | 0.469% to 0.583% | 0.422% to 0.537% |
| Unresolved, equal | 12,266 | 12,262 |
| Unresolved, adaptive | 12,270 | 12,263 |
| Observed wrong declarations, either arm | 0 | 0 |

| X / Y / Z errors (%) before permutations | Mean saving, first seed | Second seed |
|---|---:|---:|
| 26.8 / 28.1 / 28.9 | 0.004% | 0.000% |
| 25.1 / 27.5 / 30.5 | 3.821% | 3.615% |
| 23.2 / 32.1 / 32.1 | 1.132% | 0.380% |
| 25.2 / 25.2 / 32.6 | 5.358% | 5.834% |
| 27 / 27 / 27 | −2.622% | −2.550% |
| 28.8 / 29.2 / 29.9 | 1.216% | 0.909% |
| 20.6 / 23.5 / 35.2 | 6.331% | 5.932% |

Inspect the [first run](../experiments/pilot-data/matched.csv) and [replication](../experiments/validation-data/matched.csv). The last line aggregates all labelled triples. For a family, pool the arm means over permutations before taking the ratio.

### Why such a small global gain?

Most trajectories in the first family exhaust the budget. Each unresolved trajectory costs the full cap, and a late correct decision can cost just as much. This family dominates the total cost. For the balanced channel, the scheduler actually costs more. Reporting just the best family would give a misleading summary.

The primary measure is one minus the ratio of mean capped costs. Let A be the adaptive cost, B the equal cost and r their ratio of means. Compute the paired influence values $(rB-A)/\bar B$ and combine their within-triple sample variances for a stratified Monte Carlo standard error. The intervals use ±1.96 standard errors. They concern simulation noise conditional on this test set. They are distinct from the nominal 99% sign guarantee. Zero observed errors does not establish zero risk.

The two seeds check reproducibility within an exploratory design. Neither external validation nor preregistration is claimed. The channels are selected examples, not a deployment distribution.

## Reproduce

From the repository root with the experiment requirements installed:

```sh
cd experiments
python matched.py --out replication/first
python matched.py --seed 446207 --out replication/second
python -m unittest -v test_matched
```

Future comparisons should vary the cost of changing bases, the grid spacing, drift and allocation rules. Treat drift separately because the confidence argument assumes stationarity.
