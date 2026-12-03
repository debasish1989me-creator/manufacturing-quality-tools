"""Checks the definitions against cases worked by hand.  Run:  python -m unittest -v"""
import math
import unittest

import am_indicator_eval as m


def build(bid, defect, scores, split=m.HELD, baseline=None):
    baseline = baseline or [0.0] * len(scores)
    return m.Build(bid, split, defect, [(i + 1, s, v) for i, (s, v) in enumerate(zip(scores, baseline))])


ALARM = lambda r: r[1] >= 0.5


class Definitions(unittest.TestCase):
    def setUp(self):
        # A: defect observable at layer 5; alarms at layers 1 and 4; layers 6-8 come after the defect and are ignored
        self.a = build("A", 5, [0.9, 0.1, 0.1, 0.8, 0.1, 0.9, 0.9, 0.9])
        # B: clean build, one alarm at layer 2
        self.b = build("B", None, [0.1, 0.7, 0.1, 0.1])
        # C: defect observable at layer 3, never flagged
        self.c = build("C", 3, [0.1, 0.1, 0.1])

    def test_positive_window(self):
        self.assertTrue(m.is_positive(3, 5, 2))
        self.assertTrue(m.is_positive(5, 5, 2))
        self.assertFalse(m.is_positive(2, 5, 2))
        self.assertFalse(m.is_positive(6, 5, 2))
        self.assertFalse(m.is_positive(3, None, 2))

    def test_two_builds(self):
        r = m.evaluate([self.a, self.b], ALARM, horizon=2)
        self.assertEqual(r["layers_evaluated"], 9)             # 5 from A (layers 1-5) + 4 from B
        self.assertEqual(r["false_alarm_layers"], 2)           # A layer 1 (too early) and B layer 2
        self.assertAlmostEqual(r["false_alarms_per_100_layers"], 200 / 9)
        self.assertEqual(r["detection_rate"], 1.0)
        self.assertEqual(r["lead_time_layers_median"], 1)      # alarm at layer 4, defect at layer 5

    def test_missed_build(self):
        r = m.evaluate([self.a, self.b, self.c], ALARM, horizon=2)
        self.assertEqual(r["detection_rate"], 0.5)
        self.assertEqual(r["layers_evaluated"], 12)
        self.assertAlmostEqual(r["false_alarms_per_100_layers"], 200 / 12)

    def test_wider_horizon_turns_early_alarm_into_detection(self):
        r = m.evaluate([self.a], ALARM, horizon=4)
        self.assertEqual(r["false_alarm_layers"], 0)
        self.assertEqual(r["lead_time_layers_median"], 4)      # first true alarm is now layer 1

    def test_no_defective_builds(self):
        r = m.evaluate([self.b], ALARM, horizon=2)
        self.assertIsNone(r["detection_rate"])
        self.assertIsNone(r["lead_time_layers_median"])

    def test_threshold_respects_budget(self):
        dev = [build("D1", None, [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0], split=m.DEV)]
        t = m.threshold_for_budget(dev, 1, horizon=2, budget_per_100=20.0)       # 2 false alarms allowed in 10 layers
        r = m.evaluate(dev, lambda row: row[1] >= t, 2)
        self.assertEqual(r["false_alarm_layers"], 2)
        t0 = m.threshold_for_budget(dev, 1, horizon=2, budget_per_100=0.0)       # none allowed
        self.assertEqual(m.evaluate(dev, lambda row: row[1] >= t0, 2)["false_alarm_layers"], 0)

    def test_threshold_with_ties_never_exceeds_budget(self):
        dev = [build("D1", None, [0.5] * 10, split=m.DEV)]
        t = m.threshold_for_budget(dev, 1, horizon=2, budget_per_100=20.0)
        self.assertEqual(m.evaluate(dev, lambda row: row[1] >= t, 2)["false_alarm_layers"], 0)

    def test_calibration_perfect_and_worst(self):
        good = build("G", 4, [0.0, 1.0, 1.0, 1.0])            # horizon 2: layers 2-4 positive
        c = m.calibration([good], horizon=2)
        self.assertEqual(c["brier_score"], 0.0)
        self.assertEqual(c["expected_calibration_error"], 0.0)
        bad = build("W", 4, [1.0, 0.0, 0.0, 0.0])
        self.assertEqual(m.calibration([bad], horizon=2)["brier_score"], 1.0)

    def test_calibration_needs_probabilities(self):
        self.assertIsNone(m.calibration([build("X", None, [3.2, 0.1])], horizon=2))

    def test_brier_by_hand(self):
        b = build("H", 2, [0.2, 0.6])                          # horizon 0: only layer 2 positive
        c = m.calibration([b], horizon=0)
        self.assertAlmostEqual(c["brier_score"], ((0.2 - 0) ** 2 + (0.6 - 1) ** 2) / 2)

    def test_study_uses_development_only_for_thresholds(self):
        builds = {
            "D": build("D", None, [0.1, 0.2, 0.3, 0.4], split=m.DEV, baseline=[1, 2, 3, 4]),
            "H": build("H", 3, [0.1, 0.9, 0.9, 0.9], split=m.HELD, baseline=[1, 1, 9, 9]),
        }
        res = m.run_study(builds, horizon=1, budget=0.0, indicator_threshold=None, baseline_threshold=None, n_boot=0)
        self.assertEqual(res["development"]["indicator"]["false_alarm_layers"], 0)
        self.assertEqual(res["heldout"]["indicator"]["detection_rate"], 1.0)
        self.assertEqual(res["heldout"]["indicator"]["lead_time_layers_median"], 1)
        self.assertEqual(res["heldout"]["baseline"]["lead_time_layers_median"], 0)

    def test_low_baseline_direction(self):
        builds = {"H": build("H", 2, [0.0, 0.0], baseline=[10.0, 2.0])}
        res = m.run_study(builds, horizon=0, budget=None, indicator_threshold=0.5, baseline_threshold=5.0,
                          baseline_direction="low", n_boot=0)
        self.assertEqual(res["heldout"]["baseline"]["detection_rate"], 1.0)
        self.assertEqual(res["heldout"]["indicator"]["detection_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
