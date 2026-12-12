import unittest

import numpy as np

from matched import FAMILIES, LOOKS, OPTIONS, N_LEVELS, compare, run


class Scheduling(unittest.TestCase):
    def test_schedules_allow_shared_axis_grid(self):
        counts = [1000]
        for b in LOOKS[1:]:
            targets = OPTIONS * (b // 12)
            self.assertTrue(np.all(targets.sum(axis=1) == b))
            self.assertGreater(targets.min(), counts[-1])
            counts.extend(sorted(set(targets.ravel())))
        self.assertEqual(len(counts), N_LEVELS)
        self.assertEqual(len(counts), len(set(counts)))

    def test_uniform_selector_has_identical_paired_trajectories(self):
        def equal(s, n):
            return np.full_like(n, 4)
        for q in FAMILIES.values():
            results = compare(q, 128, np.random.default_rng(1998), selector=equal)
            for result in results:
                np.testing.assert_array_equal(*result.T)

    def test_repeatable_and_capped(self):
        rows = run(12, 203)
        self.assertEqual(rows, run(12, 203))
        self.assertEqual(rows[-1]["n"], 31*12)
        for r in rows:
            self.assertLessEqual(r["mean_adaptive"], LOOKS[-1])
            self.assertGreaterEqual(r["mean_equal"], LOOKS[0])
