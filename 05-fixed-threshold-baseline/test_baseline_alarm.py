"""Checks the baseline against values worked by hand.  Run:  python -m unittest -v"""
import csv
import os
import tempfile
import unittest

import baseline_alarm as b


class Arithmetic(unittest.TestCase):
    def test_ewma_by_hand(self):
        self.assertEqual(b.ewma([10, 20, 30], 1.0), [10, 20, 30])
        z = b.ewma([10, 20, 30], 0.5)                      # 10; 0.5*20+0.5*10=15; 0.5*30+0.5*15=22.5
        self.assertEqual(z, [10, 15.0, 22.5])

    def test_nearest_rank_percentile(self):
        v = [5, 1, 4, 2, 3]
        self.assertEqual(b.nearest_rank_percentile(v, 100), 5)
        self.assertEqual(b.nearest_rank_percentile(v, 80), 4)   # ceil(0.8*5)=4th smallest
        self.assertEqual(b.nearest_rank_percentile(v, 50), 3)
        self.assertEqual(b.nearest_rank_percentile(v, 1), 1)

    def test_sigma_limit_mean_and_sd(self):
        r = b.limit([2, 4, 4, 4, 5, 5, 7, 9], "sigma", 3.0, 99, False, "high")   # mean 5, sample sd sqrt(32/7)
        self.assertAlmostEqual(r["centre"], 5.0)
        self.assertAlmostEqual(r["spread"], (32 / 7) ** 0.5)
        self.assertAlmostEqual(r["limit"], 5.0 + 3 * (32 / 7) ** 0.5)
        low = b.limit([2, 4, 4, 4, 5, 5, 7, 9], "sigma", 3.0, 99, False, "low")
        self.assertAlmostEqual(low["limit"], 5.0 - 3 * (32 / 7) ** 0.5)

    def test_robust_limit_ignores_an_outlier(self):
        r = b.limit([1, 2, 3, 4, 100], "sigma", 2.0, 99, True, "high")           # median 3, MAD 1
        self.assertEqual(r["centre"], 3)
        self.assertAlmostEqual(r["spread"], 1.4826)
        self.assertAlmostEqual(r["limit"], 3 + 2 * 1.4826)

    def test_alarm_direction(self):
        self.assertTrue(b.alarm(5, 5, "high"))
        self.assertFalse(b.alarm(4.9, 5, "high"))
        self.assertTrue(b.alarm(5, 5, "low"))
        self.assertFalse(b.alarm(5.1, 5, "low"))


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        self.builds, self.layers = os.path.join(d, "builds.csv"), os.path.join(d, "layers.csv")
        with open(self.builds, "w", newline="") as f:
            csv.writer(f).writerows([["build_id", "split", "defect_observable_layer"],
                                     ["D1", "development", ""], ["D2", "development", "4"], ["H1", "heldout", "3"]])
        rows = [["build_id", "layer", "reading"]]
        rows += [["D1", i + 1, v] for i, v in enumerate([10, 12, 8, 10])]          # clean: all four layers are in-control
        rows += [["D2", i + 1, v] for i, v in enumerate([10, 50, 60, 70])]         # defect at 4, horizon 2: only layer 1 is in-control
        rows += [["H1", i + 1, v] for i, v in enumerate([10, 999, 999])]           # held-out: must not affect the limit
        with open(self.layers, "w", newline="") as f:
            csv.writer(f).writerows(rows)

    def tearDown(self):
        self.tmp.cleanup()

    def test_fit_uses_only_in_control_development_layers(self):
        spec = b.fit(self.layers, self.builds, "reading", horizon=2, k=2.0, today="2026-12-02")
        self.assertEqual(spec["reference"], {"development_builds": 2, "in_control_layers": 5, "alarms_on_reference_per_100_layers": 0.0})
        self.assertAlmostEqual(spec["centre"], 10.0)                               # mean of 10, 12, 8, 10, 10
        self.assertAlmostEqual(spec["spread"], 2 ** 0.5)                           # sample sd: sqrt(8/4)
        self.assertAlmostEqual(spec["limit"], 10 + 2 * 2 ** 0.5)

    def test_apply_is_frozen_and_ready_for_tool_1(self):
        spec = b.fit(self.layers, self.builds, "reading", horizon=2, k=2.0)
        out = os.path.join(self.tmp.name, "out.csv")
        res = b.apply(spec, self.layers, out)
        self.assertEqual(res, {"layers": 11, "alarm_layers": 5, "builds": 3})      # D2 layers 2-4 and H1 layers 2-3
        rows = list(csv.DictReader(open(out, newline="")))
        self.assertEqual([r["baseline_alarm"] for r in rows if r["build_id"] == "H1"], ["0", "1", "1"])
        self.assertEqual(rows[0]["baseline_value"], "10")
        again = b.fit(self.layers, self.builds, "reading", horizon=2, k=2.0)       # same inputs, same specification
        self.assertEqual({k: v for k, v in spec.items() if k != "created"}, {k: v for k, v in again.items() if k != "created"})

    def test_ewma_restarts_at_each_build(self):
        spec = b.fit(self.layers, self.builds, "reading", horizon=2, lam=0.5)
        out = os.path.join(self.tmp.name, "out.csv")
        b.apply(spec, self.layers, out)
        rows = list(csv.DictReader(open(out, newline="")))
        self.assertEqual([float(r["baseline_value"]) for r in rows if r["build_id"] == "D1"], [10, 11, 9.5, 9.75])
        self.assertEqual(float([r for r in rows if r["build_id"] == "D2"][0]["baseline_value"]), 10)

    def test_errors(self):
        with self.assertRaises(ValueError):
            b.fit(self.layers, self.builds, "no_such_column", horizon=2)
        with self.assertRaises(ValueError):
            b.fit(self.layers, self.builds, "reading", horizon=2, lam=0.0)
        spec = b.fit(self.layers, self.builds, "reading", horizon=2)
        out = os.path.join(self.tmp.name, "out.csv")
        b.apply(spec, self.layers, out)
        with self.assertRaises(ValueError):                                        # will not overwrite an existing result column
            b.apply(spec, out, os.path.join(self.tmp.name, "out2.csv"))


if __name__ == "__main__":
    unittest.main()
