# How much weight changes the sign of a pooled association?

[Try the first reversal](https://andrsbv.github.io/six-state-boundary/weights.html) · [Abrir en español](https://andrsbv.github.io/six-state-boundary/weights.html?lang=es) · [All 80 directions](../experiments/pooling/weights.csv) · [Exact enumeration](../experiments/pooling/reweight.py) · [Independent checks](../tests/test_reweight.py) · [Data sources and limitations](pooling.md#data-and-limits)

In the adjusted Illinois table, the four possible outcomes at each pair of axes stay in exactly the same proportions. Change only how much weight two pairs contribute to the pooled table. Moving 1,591 weight units from YX to ZY leaves the pooled association negative. Moving **1,592** makes it positive. The transfer is about **0.335%** of the total weight of 475,705.

This is a sensitivity calculation on the published table. The weights are hypothetical and can imply fractional cells. We keep every outcome label fixed. The [label experiment](pooling.md) instead holds the weights fixed and exchanges outcome labels.

## A signed measurement

Use 1 as the indicator outcome at both stations. Measure the excess frequency of 11 over what the two pooled marginal frequencies predict under independence. For the pooled cells $a,b,c,d$ in 00, 01, 10, 11 order and their total $N$, the excess in parts per million is

$$
10^6 \left(\frac{d}{N}-\frac{(c+d)(b+d)}{N^2}\right)
=10^6\frac{ad-bc}{N^2}.
$$

A positive value means that 11 is more frequent than the product of the two marginal frequencies. A negative value means it is less frequent. Mutual information is nonnegative and does not convey this direction.

| Source | Original excess per million | Directions with a reversal | Smallest transfer | Before | At reversal |
| --- | ---: | ---: | --- | ---: | ---: |
| Waterloo | +3,366.72889 | 0 of 30 | None | — | — |
| Illinois | −134.97181 | 14 of 30 | YX → ZY, 1,592 of 475,705 | −0.01705 | +0.06777 |
| Toronto | −1,758.04202 | 9 of 20 | ZX → XZ, 19,001 of 777,447 | −0.06990 | +0.02264 |

“Before” uses one unit less than the first reversal. Toronto has five usable off-axis settings. Its missing YZ row stays out of both the totals and the transfer choices. Illinois includes corrections for accidentals and detector efficiency. The Toronto transcription has not been checked against its original source.

## Exhausting the choices

For each ordered pair of different observed settings, write the four donor cells as $x$ and the recipient cells as $y$. Their original totals are $n$ and $m$. Let $C$ be the four pooled cells at the original weights. A transfer of $k$ units produces

$$
C(k)=C+k\left(\frac{y}{m}-\frac{x}{n}\right),\qquad k=0,1,\ldots,n.
$$

The four changes sum to zero. The donor contributes zero weight at the last step. Multiplying the entire table by $nm$ gives integer cells $nm C + k(ny-mx)$ with the same sign of association. Python checks every positive integer step in every direction. Across the three tables this gives **5,879,483 steps**. The 23 directions with a reversal come from reusing the same observations. They are dependent comparisons.

A reversal requires strictly opposite signs. Equality at zero does not count, and there is no reversal if the original sign is zero. No exact zeros occurred in these three scans. The CSV includes the donor limit, first opposite step, counts of opposite and zero steps, and the excess before and after the first reversal. An empty threshold means no such step exists. Only the displayed values and CSV excess columns are rounded.

The smallest transfer reported for each source is the minimum over these **single directed transfers on an integer grid**. Moving weight among multiple pairs, allowing arbitrary real weights or changing how outcomes are coded defines a different problem. The calculation gives no sampling confidence, detector diagnosis or evidence of a change to the optical apparatus.

## Reproduce

Run from the repository root with Python 3.10 or later and its standard library.

```sh
python experiments/pooling/reweight.py --check
python -m unittest discover -s tests -p test_reweight.py -v
```

The tests form the pooled probabilities independently with rational arithmetic at both endpoints and around every reported reversal. One synthetic table reverses for only one interior step even though the two endpoints have the same sign. Another lands exactly on zero before crossing.

The [browser](weights.js) checks the threshold with a separate algorithm. It uses integer determinants throughout and orients the quadratic so its initial value is positive. If both endpoints are nonnegative, only an interior minimum can give a negative value. Searching for that minimum by comparing consecutive values gives a negative endpoint if one exists. Bisection then finds the first strictly negative integer step. The browser tests compare the answers to the exhaustive Python scan across all 80 directions.
