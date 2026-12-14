"""Replay the central XY claims in Python 3.10+ using only the standard library."""
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.axis_drift import comparison as calibration  # noqa: E402
from experiments.integer_mass import Binomial, decimal_bounds  # noqa: E402
from experiments.parity import Design, event_ceiling, success  # noqa: E402
from experiments.pulse import fair_threshold_upper, matched, record as pulse_record  # noqa: E402
from experiments.quantum_limit import accuracy_ceiling  # noqa: E402
from experiments.robust_parity import record as robust_record  # noqa: E402
from sixstate import __version__, crosscheck  # noqa: E402
from sixstate.crossbasis import read_settings  # noqa: E402

REFERENCE = ROOT/"experiments/detection-data/classification.csv"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def mass_bounds(n, h):
    return Binomial(n, 250000+h, 250000-h).probability


def accuracy_bounds(n, cutoff):
    a, b = mass_bounds(n, 3921), mass_bounds(n, 3922)
    # The ratio B/A increases with s. Check both sides of the proposed cut.
    for s, first, second in [(cutoff-1, b, a), (cutoff, a, b)]:
        require(first(lambda i: i == s)[1] < second(lambda i: i == s)[0],
                f"cannot establish likelihood ordering at {s}")
    left, right = a(lambda i: i < cutoff), b(lambda i: i >= cutoff)
    return tuple((x+y)/2 for x, y in zip(left, right))


def review():
    with REFERENCE.open(encoding="ascii") as file:
        rows = [r for r in csv.DictReader(file) if
                (r["n_xy"], r["a"], r["b"]) == ("1000000", "3921", "3922")]
    require(len(rows) == 1, "missing or repeated primary row")
    row = rows[0]
    cutoff = int(row["first_b"])
    lo, hi = accuracy_bounds(1_000_000, cutoff)
    saved = Fraction(row["accuracy"])
    require(saved-Fraction(1, 10**10) < lo <= hi < saved+Fraction(1, 10**10),
            "accuracy outside the stated tolerance")
    require(Fraction("0.50079798") < lo <= hi < Fraction("0.50079799"),
            "primary accuracy outside the published bracket")

    with (ROOT/"examples/xy-0.csv").open(encoding="ascii") as file:
        table = read_settings(file)
    decisions = {}
    for h, expected in [(3921, "positive"), (3922, "incompatible")]:
        table["XY"] = (250000+h, 250000-h, 250000-h, 250000+h)
        report = crosscheck(table, frame="phi+", k=1.05095, family=9)
        require(report["decision"] == expected, f"unexpected table decision at {h}")
        decisions[str(h)] = report["decision"]

    xy = accuracy_bounds(9_000_000, 4_570_588)
    comparisons = {}
    for gap in (1, 81):
        design = Design(gap=gap)
        achieved = success(design)
        ceiling = event_ceiling(design.copies, *design.indices)
        require(achieved[0] > ceiling, f"no separation for gap {gap}")
        comparisons[str(gap)] = {
            "adaptive_separable_ceiling": decimal_bounds(ceiling, ceiling)[1],
            "joint_parity_accuracy": decimal_bounds(*achieved),
        }
    robust = robust_record(9_000_000, 81)
    require(Fraction(robust["fixed_rule_lo"]) > Fraction(robust["event_hi"])
            and Fraction(robust["dependent_flip_hi"]) < Fraction(1, 4)
            and Fraction(robust["dependent_success_hi"]) < Fraction("0.500012"),
            "check readout assumptions and fixed-rule bounds")
    axis = calibration(9_000_000, 81, 3000)
    require(axis["comparison"] == "beats_separable"
            and Fraction(axis["fixed_axis_hi"]) < Fraction(axis["xy_lo"])
            and calibration(9_000_000, 81, 11606)["comparison"] == "indistinguishable",
            "check controlled and fixed-axis discrimination")
    matched_gates = matched()
    pulse = pulse_record(3000, 0)
    fair = fair_threshold_upper()
    require(matched_gates["rotation"]["comparison"] == "beats_separable"
            and matched_gates["phase"]["comparison"] == "xy_better"
            and fair < Fraction(pulse["xy_lo"]) < Fraction(pulse["separable_hi"])
            < Fraction(pulse["balanced_lo"]), "check pulse error comparisons")
    pulse["fair_threshold_hi"] = decimal_bounds(fair, fair)[1]
    feasible_lo = Fraction(comparisons["1"]["joint_parity_accuracy"][0])
    cap = accuracy_ceiling(3921, 3922, 9_000_000)
    require(xy[1] < Fraction("0.502692") < feasible_lo <= cap < Fraction("0.50338"),
            "collective success outside the published bracket")
    return {"software": __version__, "classification_sha256": hashlib.sha256(
                REFERENCE.read_bytes()).hexdigest(),
            "expected_table_decisions": decisions, "first_b": cutoff,
            "nine_setting_accuracy_bounds": decimal_bounds(lo, hi),
            "all_xy_accuracy_bounds": decimal_bounds(*xy),
            "pair_comparisons": comparisons,
            "fixed_rule_25_percent_budget": robust,
            "axis_drift_at_three_degrees": axis,
            "matched_gate_fidelity": matched_gates,
            "rotation_error_at_three_degrees": pulse,
            "arbitrary_measurement_bounds": decimal_bounds(feasible_lo, cap),
            "copies": 9_000_000, "priors": ["1/2", "1/2"],
            "scope": "Internal checks for two contrasts of specified IID states."}


if __name__ == "__main__":
    print(json.dumps(review(), indent=2))
