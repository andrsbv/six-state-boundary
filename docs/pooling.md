# When outcome labels change the pooled answer

[Try the original counts](https://andrsbv.github.io/six-state-boundary/pooling.html?source=illinois) · [Swap Y at station A](https://andrsbv.github.io/six-state-boundary/pooling.html?source=illinois&code=010000) · [Abrir en español](https://andrsbv.github.io/six-state-boundary/pooling.html?lang=es) · [All codes](../experiments/pooling/codes.csv) · [Omissions](../experiments/pooling/summary.csv)

In the adjusted Illinois table, exchange 0 and 1 on the first station’s Y axis. Only YX and YZ move. The pooled mutual information jumps from **0.2103 to 773.5763 microbits per count**. The same analysis with each axis pair kept separate gives **1,664.2679** under either labeling. The 475,705 off-axis counts are unchanged.

## What moved?

| Illinois | 00 | 01 | 10 | 11 |
| --- | ---: | ---: | ---: | ---: |
| YX, recorded | 17,423 | 21,755 | 21,207 | 18,804 |
| YX, swap AY | 21,207 | 18,804 | 17,423 | 21,755 |
| YZ, recorded | 19,900 | 19,649 | 20,761 | 19,330 |
| YZ, swap AY | 20,761 | 19,330 | 19,900 | 19,649 |
| Sum of six pairs, recorded | 120,312 | 120,528 | 117,454 | 117,411 |
| Sum of six pairs, swap AY | 124,957 | 117,258 | 112,809 | 120,681 |

The large opposite agreement contrasts of YX and ZY partly cancel when pooled. Swapping AY reverses the sign of YX while leaving ZY alone. The signed bars in the viewer show $(a-b-c+d)/n$ on a common scale of −20% to +20%. Mutual information also accounts for the two station marginals, so the bars are a visual aid only.

## Counting conventions

Label a measurement by the two chosen axes $S$. Write the station outcomes as $U,V$. The six switches are ordered AX, AY, AZ, BX, BY, BZ. A 1 exchanges 0 with 1 **everywhere** that station used that axis. For example, code `010000` acts on both YX and YZ. Read the CSV code column as text to preserve leading zeros.

There are $2^6=64$ codes. Complementing all three switches at a station just exchanges entire rows or columns of the pooled table. That preserves information and groups the codes into 16 classes of four, with possible additional numerical ties. These are alternative descriptions of one data set, never independent replications.

For a table $x$ of four nonnegative weights with positive sum $n$, let $r_i$ and $c_j$ be its row and column sums. Compute the empirical mutual information in bits per count.

$$
I(x)=\\sum_{i,j:x_{ij}>0}\\frac{x_{ij}}{n}\\log_2\\frac{n x_{ij}}{r_i c_j}.
$$

The quantity on the left below is the count-weighted conditional information. On the right, the tables are summed cell by cell before measuring association. $P_s$ is the row and column permutation selected for setting $s$ and $N=\\sum_s n_s$.

$$
I(U;V\\mid S)=\\sum_s\\frac{n_s}{N} I(P_s x_s)
\\qquad
I_{\\mathrm{pool}}=I\\left(\\sum_s P_s x_s\\right).
$$

In each individual row of settings the permutation merely reindexes the summands of $I$. The weighted conditional value therefore cannot change. Across settings those permutations can differ, so they need not factor out of the sum. See [Stanford’s notes on mutual and conditional information](https://web.stanford.edu/class/stats311/OldSyllabi/full_notes.pdf#page=12) and [Penn State on two-way tables](https://online.stat.psu.edu/stat504/Lesson03).

## Results and controls

All values below are **microbits per count** (bits multiplied by one million). Rounding happens after aggregation.

| Table | Pairs | Total | By pair | Pooled as recorded | Pooled min | Pooled max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Waterloo | 6 | 78,234 | 189.9326 | 130.9106 | 0.0495 | 130.9106 |
| Illinois | 6 | 475,705 | 1,664.2679 | 0.2103 | 0.0145 | 773.5763 |
| Toronto | 5 | 777,447 | 6,767.6485 | 35.6908 | 14.6582 | 4,964.3012 |

For each source, repeat the scan with each observed pair omitted in turn and recompute the weights. Pooling gave a smaller value throughout the 3 complete scans and 17 omissions (1,280 comparisons). This observation depends on the tables.

- Two equally weighted settings with counts (1,0,0,1) and (0,1,1,0) give one bit within settings and zero pooled.
- Two constant settings (2,0,0,0) and (0,0,0,2) give zero within settings and one bit pooled.

These exact counterexamples rule out a general ordering. Neither the maxima nor the number of comparisons is a significance test. The practical implication is to preserve axis labels alongside the four counts. If you pool, report the coding convention.

## Data and limits

This exploratory reanalysis uses existing measurements. The question arose from the [parity and marginals example](residuals.md#four-contributions). No new photons were acquired. Mutual information describes empirical frequency tables and can be positive from sampling noise. The analysis cannot establish a physical mechanism, entanglement or a secret-key rate.

- [Waterloo counts](../examples/waterloo.csv) come from [Lavoie et al., Table III](https://arxiv.org/pdf/1005.1258#page=9), photons B and D.
- [Illinois counts](../experiments/detectors/illinois-adjusted.csv) come from [Altepeter, James and Kwiat, Figure 7b](https://research.physics.illinois.edu/QI/Photonics/tomography-files/tomo_chapter_2004.pdf#page=30). The published counts include corrections for accidentals and detector efficiency.
- [Toronto counts](../examples/toronto.csv) use the [existing transcription](basis-plan.md). The original table remains unverified here. YZ has no usable row. It is excluded from all totals and cannot be selected for omission.

## Reproduce

From the repository root, using Python 3.10 or later and the standard library, run

```sh
python experiments/pooling/study.py --check
python -m unittest discover -s tests -p test_pooling.py -v
```

[The implementation](../sixstate/pooling.py) uses 50-digit decimal arithmetic. The CSV files store bits rounded to 15 decimal places. [The tests](../tests/test_pooling.py) independently use $H(U)+H(V)-H(U,V)$ for all 624 nonempty tables with cell entries from 0 through 4 and all 1,280 empirical comparisons. They also test the two counterexamples, missing settings, local switch scope and whole-station symmetry. The browser suite compares the independent JavaScript CSV outputs to Python within $2\\times10^{-15}$ bits per count. Open [the viewer](pooling.html) locally without a server.
