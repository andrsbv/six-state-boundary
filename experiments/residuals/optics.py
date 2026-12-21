"""Cross-check equal probabilities and scores with explicit complex projectors."""
import argparse
from itertools import product
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from residuals.study import analyze, tables


def projectors(setting):
    axes = {
        "X": np.array([[1, 1], [1, -1]]) / np.sqrt(2),
        "Y": np.array([[1, 1j], [1, -1j]]) / np.sqrt(2),
        "Z": np.eye(2),
    }
    vectors = [np.kron(x, y) for x, y in product(*(axes[k] for k in setting))]
    return np.array([np.outer(v, v.conj()) for v in vectors])


def bell_states():
    for left, right in [(0, 3), (1, 2)]:
        for sign in (1, -1):
            v = (np.eye(4)[left] + sign * np.eye(4)[right]) / np.sqrt(2)
            yield np.outer(v, v.conj())


def check(helper=None):
    checked = 0
    worst_prob = worst_score = 0.0
    for _, table in tables():
        for mode in ("shared", "local"):
            for setting, row in analyze(table, mode)["rows"].items():
                projection = projectors(setting)
                counts = np.array(row["counts"])
                mu = float(row["expected"])
                for rho in bell_states():
                    p = np.trace(projection @ rho, axis1=1, axis2=2)
                    np.testing.assert_allclose(p, 0.25, rtol=0, atol=1e-15)
                    worst_prob = max(worst_prob, float(np.max(abs(p - 0.25))))
                    pred = mu * p.real
                    scores = [np.sum((counts - pred)**2 / (2 * pred))]
                    if helper is not None:
                        scores.append(helper(mu, rho, counts, projection, np.zeros(4)))
                    target = float(row["score"])
                    np.testing.assert_allclose(scores, target, rtol=0, atol=1e-9)
                    worst_score = max(worst_score, *(abs(float(v) - target) for v in scores))
                    checked += 1
    return checked, worst_prob, worst_score


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kwiat", action="store_true", help="also call the installed log_likelyhood")
    args = parser.parse_args()
    helper = None
    if args.kwiat:
        import QuantumTomography as qt
        helper = qt.log_likelyhood
        print("External check with", qt.__file__)
    count, prob_error, score_error = check(helper)
    print(f"{count} cases, max absolute error for probabilities {prob_error:.6g}, scores {score_error:.6g}")
