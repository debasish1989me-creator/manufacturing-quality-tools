"""Checks the model against cases with a known answer.  Run:  python -m unittest -v"""
import csv
import math
import os
import tempfile
import unittest

import risk_score as rs


class Model(unittest.TestCase):
    def test_solve(self):
        x = rs.solve([[2.0, 1.0], [1.0, 3.0]], [3.0, 5.0])          # 2x + y = 3, x + 3y = 5  ->  x = 0.8, y = 1.4
        self.assertAlmostEqual(x[0], 0.8)
        self.assertAlmostEqual(x[1], 1.4)
        with self.assertRaises(ValueError):
            rs.solve([[1.0, 2.0], [2.0, 4.0]], [1.0, 2.0])

    def test_sigmoid(self):
        self.assertEqual(rs.sigmoid(0.0), 0.5)
        self.assertAlmostEqual(rs.sigmoid(800.0), 1.0)
        self.assertAlmostEqual(rs.sigmoid(-800.0), 0.0)

    def test_single_yes_no_feature_has_a_closed_form(self):
        # feature 0: 2 positives in 10;  feature 1: 6 positives in 10.  Without a penalty, the fitted
        # probabilities must equal those two rates exactly: 0.2 and 0.6.
        xs = [[0.0]] * 10 + [[1.0]] * 10
        ys = [1, 1] + [0] * 8 + [1] * 6 + [0] * 4
        w, converged, _ = rs.fit_logistic(xs, ys, ridge=0.0)
        self.assertTrue(converged)
        self.assertAlmostEqual(rs.sigmoid(w[0]), 0.2, places=6)
        self.assertAlmostEqual(rs.sigmoid(w[0] + w[1]), 0.6, places=6)
        self.assertAlmostEqual(w[1], math.log(0.6 / 0.4) - math.log(0.2 / 0.8), places=6)

    def test_perfect_separation_stays_finite_with_a_penalty(self):
        xs = [[-1.0]] * 5 + [[1.0]] * 5
        ys = [0] * 5 + [1] * 5
        w, converged, _ = rs.fit_logistic(xs, ys, ridge=1.0)
        self.assertTrue(converged)
        self.assertTrue(0 < w[1] < 10)

    def test_uninformative_feature_gets_no_weight(self):
        xs = [[-1.0], [1.0]] * 10
        ys = [0, 0, 1, 1] * 5                                       # outcome unrelated to the feature
        w, _, _ = rs.fit_logistic(xs, ys, ridge=0.0)
        self.assertAlmostEqual(w[1], 0.0, places=6)
        self.assertAlmostEqual(rs.sigmoid(w[0]), 0.5, places=6)


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        self.builds, self.layers = os.path.join(d, "builds.csv"), os.path.join(d, "layers.csv")
        with open(self.builds, "w", newline="") as f:
            csv.writer(f).writerows([["build_id", "split", "defect_observable_layer"], ["D1", "development", ""],
                                     ["D2", "development", "6"], ["H1", "heldout", "3"]])
        rows = [["build_id", "layer", "heat", "noise"]]
        rows += [["D1", i + 1, v, n] for i, (v, n) in enumerate(zip([1, 2, 1, 2, 1, 2], [5, 3, 4, 6, 5, 4]))]
        rows += [["D2", i + 1, v, n] for i, (v, n) in enumerate(zip([1, 2, 1, 7, 8, 9, 99, 99], [4, 5, 6, 3, 5, 4, 5, 5]))]   # layers 7-8 come after the defect
        rows += [["H1", i + 1, v, n] for i, (v, n) in enumerate(zip([1, 8, 9], [5, 5, 5]))]
        with open(self.layers, "w", newline="") as f:
            csv.writer(f).writerows(rows)

    def tearDown(self):
        self.tmp.cleanup()

    def test_fit_counts_only_evaluated_development_layers(self):
        spec = rs.fit(self.layers, self.builds, ["heat", "noise"], horizon=2, today="2026-12-03")
        self.assertEqual(spec["fit"]["layers"], 12)                # 6 from D1 + layers 1-6 of D2; H1 and D2 layers 7-8 excluded
        self.assertEqual(spec["fit"]["positive_layers"], 3)        # D2 layers 4, 5, 6
        self.assertGreater(spec["weights"][0], 0)                  # more heat, more risk
        self.assertLess(spec["fit"]["log_loss"], spec["fit"]["log_loss_of_constant_base_rate"])
        self.assertGreater(abs(spec["weights"][0]), abs(spec["weights"][1]))

    def test_apply_is_frozen_and_scores_heldout(self):
        spec = rs.fit(self.layers, self.builds, ["heat", "noise"], horizon=2)
        out = os.path.join(self.tmp.name, "scored.csv")
        res = rs.apply(spec, self.layers, out)
        self.assertEqual(res, {"layers": 17, "builds": 3})
        with open(out, newline="") as f:
            h1 = [float(r["indicator_score"]) for r in csv.DictReader(f) if r["build_id"] == "H1"]
        self.assertTrue(all(0.0 <= p <= 1.0 for p in h1))
        self.assertLess(h1[0], h1[1])
        self.assertLess(h1[1], h1[2])
        again = rs.fit(self.layers, self.builds, ["heat", "noise"], horizon=2)
        self.assertEqual(spec["weights"], again["weights"])
        with self.assertRaises(ValueError):                         # will not overwrite an existing score column
            rs.apply(spec, out, os.path.join(self.tmp.name, "again.csv"))

    def test_errors(self):
        with self.assertRaises(ValueError):
            rs.fit(self.layers, self.builds, ["missing"], horizon=2)
        with self.assertRaises(ValueError):
            rs.fit(self.layers, self.builds, [], horizon=2)
        with open(self.builds, "w", newline="") as f:               # no defective development build: nothing to learn
            csv.writer(f).writerows([["build_id", "split", "defect_observable_layer"], ["D1", "development", ""],
                                     ["D2", "development", ""], ["H1", "heldout", "3"]])
        with self.assertRaises(ValueError):
            rs.fit(self.layers, self.builds, ["heat"], horizon=2)


if __name__ == "__main__":
    unittest.main()
