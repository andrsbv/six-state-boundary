"""Rational checks on control choices, thresholds and published witnesses."""
from collections import Counter
import csv
from decimal import Decimal, localcontext
from fractions import Fraction as F
from itertools import product
import unittest

from experiments import pulse as p


class TestPulse(unittest.TestCase):
    def test_new_angular_resolution(self):
        with localcontext() as ctx:
            ctx.prec = 55
            for g in (0, 1, 381, 1429, 1970, 2999999, 3003000, 5000000):
                x = Decimal(g)*Decimal("3.141592653589793238462643383279502884197")/180000000
                for parity, (lo, hi) in enumerate(p.trig_micro(g)):
                    ref = term = x if parity else Decimal(1)
                    for k in range(2+parity, 40, 2):
                        term *= -x*x/(k*(k-1))
                        ref += term
                    self.assertLessEqual(lo, ref)
                    self.assertGreaterEqual(hi, ref)
                    self.assertLessEqual(hi-lo, F(2, 10**15))
                if not g % 1000:
                    self.assertEqual(p.trig_micro(g), p.trig(g//1000))

    def test_table_and_references(self):
        self.assertEqual(p.grid(), p.OUTPUT.read_text(encoding="ascii"))
        with p.OUTPUT.open(encoding="ascii") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([(int(r["rotation_mdeg"]), int(r["phase_udeg"])) for r in rows],
                         list(product(p.ROTATIONS, p.PHASES)))
        self.assertEqual(Counter(r["comparison"] for r in rows),
                         {"beats_separable": 21, "unresolved": 43, "xy_better": 24})
        for row in rows:
            fair, lo, hi, xy, cap = (F(row[k]) for k in
                                     ("fair_lo", "balanced_lo", "policy_hi", "xy_lo", "separable_hi"))
            self.assertTrue(F(1, 2) < fair <= lo <= hi < 1)
            self.assertTrue(xy < cap)
            self.assertEqual(lo > cap, row["comparison"] == "beats_separable")
            self.assertEqual(hi < xy, row["comparison"] == "xy_better")

    def test_balancing_includes_rounding(self):
        for d in (*p.ROTATIONS, 4, 120, 3455):
            w, c = p.weight(d), 1-p.T
            exact = c/(2*c-w)
            self.assertEqual((1-2*exact)*c, -exact*w)
            q = F(p.balanced_ppm(d), p.PPM)
            self.assertLessEqual(abs(q-exact), F(1, 2*p.PPM))
            self.assertLessEqual(max(abs((1-2*q)*c+2*q*e) for e in (0, w)),
                                 exact*w+c/p.PPM)
        row = p.record(3000, 0)
        self.assertEqual(row["pulse_ppm"], 500317)
        self.assertEqual((row["first_b"], row["fair_first_b"]), (7052135, 7050822))
        self.assertLess(F(row["fair_lo"]), p.fair_threshold_upper())
        self.assertLess(p.fair_threshold_upper(), F(row["xy_lo"]))
        self.assertGreater(F(row["balanced_lo"])-p.fair_threshold_upper(), F(55, 10000))

    def test_witness_neighbors(self):
        w = p.witnesses()
        self.assertEqual((w["fair_mdeg"], w["balanced_mdeg"], w["phase_loss_udeg"]),
                         (2447, 3455, 1970))
        xy, cap = map(F, p.references())
        for field, key in [("fair_mdeg", "fair_lo"), ("balanced_mdeg", "balanced_lo")]:
            self.assertGreater(F(p.record(w[field], 0)[key]), cap)
            self.assertLessEqual(F(p.record(w[field]+1, 0)[key]), cap)
        for d, g in w["phase_win_udeg"].items():
            if g is not None:
                self.assertGreater(F(p.record(d, g)["balanced_lo"]), cap)
            self.assertLessEqual(F(p.record(d, 0 if g is None else g+1)["balanced_lo"]), cap)
        self.assertLess(F(w["loss_hi"]), xy)
        self.assertGreater(p.upper(w["phase_loss_udeg"]-1), xy)

    def test_matched_fidelity(self):
        pair = p.matched()
        self.assertEqual(pair["phase"]["phase_udeg"], 500*pair["rotation"]["rotation_mdeg"])
        self.assertEqual(pair["rotation"]["comparison"], "beats_separable")
        self.assertEqual(pair["phase"]["comparison"], "xy_better")
        self.assertEqual(pair["infidelity"], ["0.000000000812", "0.000000000813"])

    def test_interactive_pairs(self):
        for angle in range(0, 3001, 500):
            item = p.matched(angle)
            self.assertEqual(item["rotation"]["rotation_mdeg"]*500, angle)
            self.assertEqual(item["phase"]["phase_udeg"], angle)
            for key in ("rotation", "phase"):
                cell = item[key]
                self.assertTrue(F(".675") < F(cell["balanced_lo"]) <= F(cell["policy_hi"]) < F(".7"))
        with self.assertRaises(ValueError):
            p.matched(1501)

    def test_count_rule_and_ties(self):
        row = p.record(3000, 0)
        counts = [3320250, 3249750, 1250250, 1179750]
        self.assertEqual(p.decide(row, counts)["decision"], "A")
        counts[0] += 20
        counts[1] -= 20
        self.assertEqual(p.decide(row, counts)["decision"], "A")
        self.assertEqual(p.decide(row, counts, fair=True)["decision"], "B")
        # With N even every reachable score is even. Exercise an attainable tie.
        counts = [p.N//2+130571, p.N//2-130571, 0, 0]
        score = 54*130571
        for cutoff, answer in ((score, "B"), (score+1, "A")):
            self.assertEqual(p.decide(dict(row, first_b=cutoff), counts)["decision"], answer)

    def test_reject_invalid_inputs(self):
        for d, g in ((-1, 0), (5001, 0), (0, -1), (0, 3001), (0, True), (3.0, 10)):
            with self.assertRaises(ValueError):
                p.record(d, g)
        for a in (-1, True, 0., 25000001):
            with self.assertRaises(ValueError):
                p.trig_micro(a)
        for counts in ([0]*4, [p.N], [p.N+1, -1, 0, 0], [p.N-1, True, 0, 0], [9e6, 0, 0, 0]):
            with self.assertRaises(ValueError):
                p.decide(p.record(0, 0), counts)
