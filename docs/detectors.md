# When the order of a JSON file changes a tomography fit

[Interactive replay](https://andrsbv.github.io/six-state-boundary/detectors.html) · [Analysis plan](https://github.com/andrsbv/six-state-boundary/blob/30616af4bad5311d147416ef5c178eaa9b7155f5/docs/detector-plan.md) · [KwiatLab PR 71](https://github.com/KwiatLab/Quantum-Tomography/pull/71) · [Replay code](../experiments/detectors/replay.py) · [Base CSV](../experiments/detectors/base.csv) · [Proposed CSV](../experiments/detectors/pr71.csv)

A two-qubit experiment records four outcomes at each of nine analyzer settings. A JSON export may list them in any order. In a test of the two-detector importer in Quantum-Tomography, **104 of 112 files changed the fitted matrix beyond tolerance on the base revision. All 112 reproduced their reference on the proposed revision.** The ordering fix is the work of the author of KwiatLab PR 71. This repository supplies independent fixtures, measurements and an additional check for ambiguous detector IDs.

## Data correction

In the [original replay](https://github.com/andrsbv/six-state-boundary/blob/06015c399a461d8aa3664b0a555709ad5459dca4/docs/detectors.md), I transcribed DV as 17,906. [Figure 7(b), p. 30](https://research.physics.illinois.edu/QI/Photonics/tomography-files/tomo_chapter_2004.pdf#page=30) reports **19,706**. This is XZ outcome 01. The corrected XZ total is 78,901. The [cell check](../tests/test_detectors.py) now compares all 72 outcomes by polarization label in both source tables. Both revisions were rerun for every file.

The correction leaves all 112 classifications on each revision unchanged. The base solver now reaches its evaluation limit on ten files instead of nine. The largest change for PR 71 is now 5.294 × 10⁻⁷, previously 2.354 × 10⁻⁷. All Waterloo results are unchanged. See [the correction record](https://github.com/andrsbv/six-state-boundary/issues/2).

## What was measured

For each source, fit a reference file in detector order. Permute the four outcomes the same way within every setting, using all 24 permutations including the reference. Then shuffle all 36 records together with 32 fixed seeds. Read each file with a fresh `Tomography` object via `import_data`, followed by `run_tomography` with default maximum likelihood estimation. Compare against the reference from the same revision and source.

| Data and order | Cases | Base within tolerance | PR 71 within tolerance | Largest entry change, base | Largest entry change, PR 71 |
|---|---:|---:|---:|---:|---:|
| Illinois, within settings | 24 | 4 | 24 | 0.504848 | 0 |
| Illinois, whole file | 32 | 0 | 32 | 0.506868 | 5.294 × 10⁻⁷ |
| Waterloo, within settings | 24 | 4 | 24 | 0.174269 | 0 |
| Waterloo, whole file | 32 | 0 | 32 | 0.174146 | 1.598 × 10⁻⁸ |

The metric is the largest absolute complex entry of the difference between the two 4 × 4 density matrices, with an inclusive threshold of 0.0001. It is neither a fidelity nor an uncertainty interval. Ten base fits on shuffled Illinois data reached the solver's 3,400-call limit. These warnings remain in the CSV. Excluding all ten still leaves 94 changes among 102 files. No proposed-revision fit reached this limit on these inputs.

A separate test checks that each imported row starts with the expected normalized pair of H, D or R vectors and contains the four matching counts in detector order. It allows whole settings to move. The base revision retained that exact layout in 2/112 cases. PR 71 did so in 112/112. The base also preserved the fit under three consistent outcome reversals per source despite changing the layout. Requiring the same array layout is stronger than requiring the same fitted matrix.

## Data and assumptions

* [Altepeter, James and Kwiat, Figure 7b, page 30](https://research.physics.illinois.edu/QI/Photonics/tomography-files/tomo_chapter_2004.pdf#page=30) gives [36 adjusted Illinois values](../experiments/detectors/illinois-adjusted.csv). The authors corrected for accidentals and detector efficiency. These values stay outside the project's confidence calculations for raw counts.
* [Lavoie et al., Table III, page 9](https://arxiv.org/pdf/1005.1258#page=9) gives the [Waterloo values](../examples/waterloo.csv). The table combines multiple acquisitions. Treating them as a two-detector JSON fixture tests software interoperability. It does not reproduce the experimental acquisition protocol.
* Detector IDs, unit exposures and zero singles are **synthetic**. Corrections and error estimation are off. H/V, D/A and R/L encode Z, X and Y. The library's example defines R by (1,i) and L by (1,−i). With this convention the ordered ID pairs (0,1), (0,3), (2,1) and (2,3) denote outcomes 00, 01, 10 and 11. This exercise only compares identical data under different serializations. It does not assign a physical handedness convention to the source experiments.

## An additional ambiguous-input case

Copy HH's `detectors_used` to HV in the library's two-detector example. Both records now name (0,1). On PR 71, exchanging their positions changes the first count row from [100, 0, 0, 100] to [0, 100, 0, 100]. For the Illinois fixture the first two values exchange 40,230 and 150. The sort has no way to distinguish the tied IDs.

The [proposed three-line guard and regression test](../experiments/detectors/unique-detectors.patch) reject repeated detector tuples **within a simultaneous measurement**. Detector reuse across settings remains valid. This targets the current one-entry-per-outcome format. It does not aggregate repeat acquisitions or check every possible wiring error. The two new parameterized cases failed on the PR revision. With the guard, all seven tests in `Tests/test_2det_json_import.py` passed, all 112 valid files retained canonical counts and four invalid imports across both sources were rejected. That first run covered just the importer module.

## After the upstream merge

KwiatLab merged [Timur Javid’s ordering fix](https://github.com/KwiatLab/Quantum-Tomography/pull/71) as [de94020](https://github.com/KwiatLab/Quantum-Tomography/commit/de940201087b089c7194dc6f3d2f9b47d8810707). The [independent replay and duplicate example](https://github.com/KwiatLab/Quantum-Tomography/pull/71#issuecomment-7900875827) are separate from that implementation.

[PR 91](https://github.com/KwiatLab/Quantum-Tomography/pull/91) applies the detector tuple check to [225dee0](https://github.com/KwiatLab/Quantum-Tomography/commit/225dee004af8e2082e8a72b2f60eb53b1d78cd37). It looks up HH and HV by basis in the regression test. Both new cases failed on that parent. The initial run passed 68 tests on the parent and 70 with the check at cb698de, with 15 warnings on each run. The two replays produced byte-identical CSV files for the 112 valid inputs, also matching the [archived PR 71 CSV](../experiments/detectors/pr71.csv) in this environment. On the parent, all four malformed inputs were accepted. The new check rejected all four.

To inspect differences in the counts themselves, [compare off-axis settings](residuals.md). This is a separate analysis with fixed outcome labels.

## Checking for duplicate detector IDs

[Swap two records](https://andrsbv.github.io/six-state-boundary/detectors.html?mode=duplicate) · [Run the comparison](../experiments/detectors/collisions.py) · [Original importer](../experiments/detectors/merged-collisions.csv) · [Proposed check](../experiments/detectors/guard-collisions.csv)

**A correct count array can hide a bad assignment.** Give both HH and HV detector pair (0,1). In the Illinois ZZ setting the importer returns 40,230 then 150 when HH comes first. Those are the expected counts. Put HV first and the two values trade places. The total stays the same.

This second experiment tests the **imported counts** before any fit. For each of two published tables and nine settings, leave eight settings alone. Try all 24 permutations of the remaining four records. Each permutation supplies one valid control and 12 faulty inputs, one for each way to copy a detector pair onto a different record. The totals count trials. The identity permutation repeats the original file for each setting.

| Result | [KwiatLab 225dee0](https://github.com/KwiatLab/Quantum-Tomography/commit/225dee004af8e2082e8a72b2f60eb53b1d78cd37) | [PR 91 at ac6a86c](https://github.com/andrsbv/Quantum-Tomography/commit/ac6a86cc1e2adeb8743241bc6aca21ce68915cd3) |
| --- | ---: | ---: |
| Valid trials with correct settings and counts | 432 / 432 | 432 / 432 |
| Faults accepted with unchanged counts | 1,296 | 0 |
| Faults accepted with different counts | 3,888 | 0 |
| Faults rejected for a duplicate pair | 0 | 5,184 |

**Why exactly one quarter?** The four counts in each setting are distinct. A copied ID can preserve the original sequence only if the tied slots are neighbors in detector order. Six of the 12 directed copies meet that condition. For each of those six, the stable sort preserves the desired order in 12 of 24 permutations. That gives 72 out of 288 trials per setting. This fraction follows from the design and says nothing about real-world error rates.

Pair each accepted input with the version that exchanges only the tied records. On the parent revision, **all 2,592 pairs** yielded different arrays. A single comparison against the expected counts would miss 1,296 faulty inputs. The proposed check rejects both orders. An additional upstream test interleaves two settings with eight distinct counts to verify that legitimate reuse still works. The full suite at ac6a86c passed 71 tests locally with 15 warnings. The 112 valid fit results still match the archived PR 71 CSV exactly in this environment.

### Inspect a fixture offline

Download an example from the [duplicate ID view](https://andrsbv.github.io/six-state-boundary/detectors.html?mode=duplicate) into the checkout, or pipe the exporter straight into the [audit](../sixstate/detector_audit.py).

```sh
python -m sixstate.detectors examples/waterloo.csv | python -m sixstate.detector_audit -
python -m sixstate.detector_audit illinois-ZZ-duplicate-0.json
```

Exit code 0 means the fixture follows this project's convention. Code 1 reports mismatched assignments, repeated IDs and missing pairs as JSON. Row numbers start at one in the file's `data` array. Code 2 reports an unreadable file or unsupported schema. The audit never rewrites records.

A one-to-one swap of two IDs has no duplicates. The audit can flag it because these fixtures specify the expected wiring. The proposed upstream check detects repeated tuples only within one simultaneous measurement and makes no such wiring assumption. Neither tool infers how a physical instrument was wired.

The browser models just the stable sort on the two affected records and their two neighbors. It reads totals from the archived CSVs. [Offline tests](../tests/test_detector_audit.py) check coverage and the combinatorial prediction. Use the external commands below to repeat the actual imports.

## Use the bridge with only Python

Run from the root of Six-State Boundary with Python 3.10 or newer.

```sh
python -m sixstate.detectors examples/waterloo.csv > waterloo.json
python -m unittest discover -s tests -p 'test_detectors.py'
```

`fixture(table)` and `restore(payload)` in [sixstate.detectors](../sixstate/detectors.py) support this narrow, lossless fixture convention. The inverse accepts arbitrary row order and rejects duplicate outcomes, incompatible detector IDs and unsupported calibration fields. Missing settings remain missing. Toronto cannot be exported as a complete fixture. Do not use the placeholders for accidental correction.

## Reproduce the external fits

These commands use a temporary directory and a separate Python 3.12 environment. The replay checks the Git blob IDs of the two changed library modules, so an unrelated installed version cannot silently replace either one. Each revision is loaded in its own process. The 32 shuffles use Python 3.12's `random.Random(seed).shuffle` with seeds 0–31. Solver results can vary slightly with numerical libraries. Compare classifications and warnings before comparing final decimal places.

```sh
work=$(mktemp -d)
python3.12 -m venv "$work/env"
py="$work/env/bin/python"
"$py" -m pip install numpy==2.4.6 scipy==1.17.1 matplotlib==3.11.0 tomli-w==1.2.0 pytest==9.2.0
git clone https://github.com/KwiatLab/Quantum-Tomography.git "$work/lab"
git -C "$work/lab" fetch origin refs/pull/71/head
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$work/lab/src"
git -C "$work/lab" checkout --detach 7e7e24c3c6ca8855c8feba64a9999e8dff281aff
"$py" experiments/detectors/replay.py base > "$work/base.csv"
git -C "$work/lab" checkout --detach 42882d806274c6d52d5f36b9c49a376782eb4e73
"$py" experiments/detectors/replay.py pr71 > "$work/pr71.csv"
patch="$PWD/experiments/detectors/unique-detectors.patch"
git -C "$work/lab" apply --check "$patch"
git -C "$work/lab" apply "$patch"
"$py" -m pytest -q "$work/lab/Tests/test_2det_json_import.py"
```

For the post-merge check, continue in the same temporary environment. The first command restores the single historical patch in this scratch checkout.

~~~sh
git -C "$work/lab" apply -R "$patch"
git -C "$work/lab" fetch origin refs/pull/91/head
git -C "$work/lab" checkout --detach 225dee004af8e2082e8a72b2f60eb53b1d78cd37
"$py" experiments/detectors/replay.py merged > "$work/merged.csv"
"$py" experiments/detectors/collisions.py merged > "$work/merged-collisions.csv"
cmp "$work/merged-collisions.csv" experiments/detectors/merged-collisions.csv
git -C "$work/lab" checkout --detach ac6a86cc1e2adeb8743241bc6aca21ce68915cd3
"$py" experiments/detectors/collisions.py guard > "$work/guard-collisions.csv"
cmp "$work/guard-collisions.csv" experiments/detectors/guard-collisions.csv
"$py" experiments/detectors/replay.py guard > "$work/guard.csv"
cmp "$work/merged.csv" "$work/guard.csv"
(cd "$work/lab" && "$py" -m pytest -q Tests)
~~~

The base and proposed revisions are public research code. OpenAI Codex generated this independent replay, the proposed guard and the accompanying tests and notes. The patch uses [the upstream MIT license](../experiments/detectors/KWIAT-LICENSE.txt). The PR links above track the status of each change.
